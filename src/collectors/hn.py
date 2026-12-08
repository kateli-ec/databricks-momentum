"""Collect Hacker News signals from the Algolia HN API: mentions (M7), Who-is-hiring posts (M6),
and comment texts for later sentiment work (D6).

Source: https://hn.algolia.com/api/v1 (search_by_date and items endpoints). Free, no key; the
documented limit is 10,000 requests per hour per IP, so requests are paced at ~2.5 per second.

1. Mentions. Monthly counts of stories and of comments matching each term, 2010-01 to 2026-11,
   from nbHits with hitsPerPage=0 and a created_at_i window. Algolia's count is only exact when
   `exhaustiveNbHits` is true; a window whose count is approximate is split in half until every
   piece is exact (the monthly total of all comments, ~300k, needs daily windows). The
   denominators are all stories and all comments per month.
   Terms: databricks, bigquery, mongodb, datadog, elasticsearch, confluent (typoTolerance=false).
   "Elastic" and "Kafka" are not used as terms because they are common words / a novelist.
2. Snowflake. The word is noisy on HN (weather, "special snowflake", Twitter "snowflake IDs",
   "snowflake schema"). Every story and comment matching "snowflake" is downloaded and a mention
   counts only if its text or thread title contains a data-platform context word and no excluded
   phrase (SNOWFLAKE_CONTEXT / SNOWFLAKE_EXCLUDE below). The raw count is kept as snowflake_raw.
3. Texts. All stories and comments matching "databricks" or "snowflake", with timestamps and
   thread titles, are saved (data/processed/step3/hn_texts.csv.gz) for sentiment analysis.
4. Who is hiring. Monthly "Ask HN: Who is hiring?" threads posted by `whoishiring` (Apr 2011+).
   Top-level comments are job posts; each is matched against HIRING_PATTERNS (case-insensitive,
   word boundaries). Total posts = top-level comments with text. The raw thread is saved with
   replies to job posts removed (they are not posts and would make the snapshot ~3x larger);
   that projection is recorded in the snapshot's params.

Raw: data/raw/hn/<date>/counts__<series>__<tag>.json.gz   (list of window responses, each with url)
     data/raw/hn/<date>/texts__<term>.json.gz              (list of page responses, each with url)
     data/raw/hn/<date>/hiring__<YYYY-MM>__<thread id>.json.gz  (one thread; per month the
                                                         thread with the most posts is used)
Processed: data/processed/step3/hn_mentions_monthly.csv, hn_hiring_monthly.csv, hn_texts.csv.gz

Usage: uv run python -m src.collectors.hn
"""
import html
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from src.collectors.common import PROCESSED, fiscal_quarter, load_raw, save_raw, snapshot_dir

API = "https://hn.algolia.com/api/v1"
START, END = pd.Timestamp("2010-01-01"), pd.Timestamp("2026-12-01")  # months 2010-01 .. 2026-11
TERMS = {
    "databricks": "databricks",
    "bigquery": "bigquery",
    "mongodb": "mongodb",
    "datadog": "datadog",
    "elasticsearch": "elasticsearch",
    "confluent": "confluent",
    "snowflake_raw": "snowflake",
}
TEXT_TERMS = ["databricks", "snowflake"]

SNOWFLAKE_CONTEXT = re.compile(
    r"\b(data ?warehouses?|warehouses?|sql|databricks|bigquery|big query|redshift|dbt|data cloud|"
    r"snowpark|snowpipe|lakehouse|etl|elt|analytics|data platforms?|data lakes?|"
    r"snowflake ?(inc|computing|db|database|stock|ipo|summit|cortex)|\$snow|nyse: ?snow|"
    r"iceberg|fivetran|looker|tableau|teradata|synapse|clickhouse|duckdb|olap|"
    r"queries|query|credits|compute|storage|databases?|data engineer(s|ing)?|pipelines?|"
    r"postgres(ql)?|oracle|aws|azure|gcp|saas|datadog|benchmarks?|tpc-?[hds]s?|vendors?)\b",
    re.I,
)
SNOWFLAKE_EXCLUDE = re.compile(
    r"snowflake[ -]?ids?\b|snowflake schema|special snowflakes?|snowflake generator|snowflakes\b|"
    r"\btor\b|snowflake (proxy|extension|bridge)|you'?re a snowflake",
    re.I,
)

HIRING_PATTERNS = {
    "databricks": r"\bdatabricks\b",
    "spark": r"\b(apache\s+spark|pyspark|spark\s+(sql|streaming)|spark)\b",
    "delta_lake": r"\bdelta\s+lake\b",
    "unity_catalog": r"\bunity\s+catalog\b",
    "databricks_any": r"\b(databricks|pyspark|apache\s+spark|delta\s+lake|unity\s+catalog)\b",
    "snowflake": r"\bsnowflake\b",
    "bigquery": r"\b(bigquery|big\s+query)\b",
    "redshift": r"\bredshift\b",
    "mongodb": r"\bmongo(db)?\b",
    "datadog": r"\bdatadog\b",
    "elasticsearch": r"\belastic\s?search\b",
    "kafka_confluent": r"\b(kafka|confluent)\b",
}

_session = requests.Session()
_lock = threading.Lock()
_last = [0.0]
RATE = 2.5  # requests per second, under 10,000 per hour


def _get(url: str, params: dict) -> tuple[str, dict]:
    for attempt in range(8):
        with _lock:
            wait = _last[0] + 1 / RATE - time.time()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            r = _session.get(url, params=params, timeout=60)
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(10 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.url, r.json()
    raise RuntimeError(f"failed after retries: {url} {params}")


def _ts(t: pd.Timestamp) -> int:
    return int(t.tz_localize("UTC").timestamp())


def _count(query: str, tag: str, a: pd.Timestamp, b: pd.Timestamp, out: list) -> int:
    """Exact count in [a, b): split the window until Algolia reports an exhaustive count."""
    params = {"tags": tag, "hitsPerPage": 0, "numericFilters": f"created_at_i>={_ts(a)},created_at_i<{_ts(b)}"}
    if query:
        params.update(query=query, typoTolerance="false")
    url, body = _get(f"{API}/search_by_date", params)
    exact = body.get("exhaustiveNbHits", False)
    if exact or (b - a) <= pd.Timedelta(hours=1):
        out.append({"url": url, "window": [str(a), str(b)], "nbHits": body["nbHits"], "exhaustiveNbHits": exact})
        return body["nbHits"]
    mid = a + (b - a) / 2
    return _count(query, tag, a, mid, out) + _count(query, tag, mid, b, out)


def _months():
    return list(pd.date_range(START, END - pd.DateOffset(months=1), freq="MS"))


def _fetch_counts(d, series: str, query: str, tag: str) -> None:
    path = d / f"counts__{series}__{tag}.json.gz"
    if path.exists():
        return
    windows = []
    for m in _months():
        nxt = m + pd.DateOffset(months=1)
        if series == "_all" and tag == "comment":
            # monthly totals are never exact: start from days
            for day in pd.date_range(m, nxt - pd.Timedelta(days=1), freq="D"):
                _count(query, tag, day, day + pd.Timedelta(days=1), windows)
        else:
            _count(query, tag, m, nxt, windows)
    save_raw(path, f"{API}/search_by_date", windows, {"series": series, "query": query, "tags": tag})


def _fetch_texts(d, term: str) -> None:
    path = d / f"texts__{term}.json.gz"
    if path.exists():
        return
    pages = []

    def grab(a, b):
        params = {"query": term, "typoTolerance": "false", "tags": "(story,comment)", "hitsPerPage": 1000,
                  "numericFilters": f"created_at_i>={_ts(a)},created_at_i<{_ts(b)}"}
        url, body = _get(f"{API}/search_by_date", params)
        if body["nbHits"] > 1000 and (b - a) > pd.Timedelta(hours=1):
            mid = a + (b - a) / 2
            grab(a, mid)
            grab(mid, b)
            return
        pages.append({"url": url, "window": [str(a), str(b)], "nbHits": body["nbHits"], "hits": body["hits"]})

    for m in _months():
        grab(m, m + pd.DateOffset(months=1))
    save_raw(path, f"{API}/search_by_date", pages, {"query": term, "tags": "(story,comment)"})


def _hiring_month(title: str) -> str | None:
    m = re.match(r"ask hn: who is hiring\? \((\w+) (\d{4})\)", title.strip().lower())
    return pd.Timestamp(f"{m.group(1)} 1 {m.group(2)}").strftime("%Y-%m") if m else None


def _save_thread(d, month: str, oid: str, listing_url: str, name: str) -> None:
    path = d / name
    if path.exists():
        return
    iurl, item = _get(f"{API}/items/{oid}", {})
    for c in item.get("children", []):
        c["children"] = []  # replies to job posts are not job posts
    save_raw(path, iurl, item, {"month": month, "thread_id": oid, "listing_url": listing_url,
                                "projection": "replies under each top-level comment removed"})


def _fetch_hiring(d) -> None:
    """Monthly threads by `whoishiring`; where a month has none, or only a small duplicate, the
    largest thread titled "Ask HN: Who is hiring? (<Month> <Year>)" by any author is used (the
    account `_whoishiring` posted Apr-May 2015; volunteers posted Jul and Dec 2011)."""
    url, body = _get(f"{API}/search_by_date", {"tags": "story,author_whoishiring", "hitsPerPage": 1000})
    best = {}
    for h in body["hits"]:
        month = _hiring_month(h["title"])
        if month and (month not in best or (h.get("num_comments") or 0) > best[month][1]):
            best[month] = (h["objectID"], h.get("num_comments") or 0, url)
    last = (END - pd.DateOffset(months=1)).strftime("%Y-%m")
    for m in pd.date_range("2011-04-01", last + "-01", freq="MS"):
        month = m.strftime("%Y-%m")
        if month in best and best[month][1] >= 50:
            continue
        q = f"Ask HN: Who is hiring? ({m:%B %Y})"
        surl, sb = _get(f"{API}/search", {"query": q, "tags": "story", "hitsPerPage": 20})
        for h in sb["hits"]:
            if _hiring_month(h["title"]) == month and (h.get("num_comments") or 0) > best.get(month, (None, -1))[1]:
                best[month] = (h["objectID"], h.get("num_comments") or 0, surl)
    for month, (oid, _, lurl) in sorted(best.items()):
        if month > last:  # thread for a month not yet complete
            continue
        _save_thread(d, month, oid, lurl, f"hiring__{month}__{oid}.json.gz")


def fetch(day: str | None = None) -> None:
    d = snapshot_dir("hn", day)
    jobs = [("_all", "", "story"), ("_all", "", "comment")]
    jobs += [(s, q, t) for s, q in TERMS.items() for t in ("story", "comment")]
    with ThreadPoolExecutor(4) as ex:
        futs = [ex.submit(_fetch_counts, d, *j) for j in jobs]
        futs += [ex.submit(_fetch_texts, d, t) for t in TEXT_TERMS]
        futs.append(ex.submit(_fetch_hiring, d))
        for f in futs:
            f.result()


def _texts(d) -> pd.DataFrame:
    rows = []
    for term in TEXT_TERMS:
        for p in load_raw(d / f"texts__{term}.json.gz")["data"]:
            for h in p["hits"]:
                is_story = "story" in h.get("_tags", [])
                text = (h.get("title") or "") + " " + (h.get("story_text") or "") if is_story else (h.get("comment_text") or "")
                rows.append({"id": h["objectID"], "term": term, "type": "story" if is_story else "comment",
                             "created_at": h["created_at"], "story_title": html.unescape(h.get("story_title") or h.get("title") or ""),
                             "text": html.unescape(re.sub(r"<[^>]+>", " ", text))})
    t = pd.DataFrame(rows).drop_duplicates(["id", "term"])
    t["month"] = t["created_at"].str[:7]
    ctx = (t["text"] + " " + t["story_title"])
    t["snowflake_data_context"] = (t["term"] == "snowflake") & ctx.map(lambda x: bool(SNOWFLAKE_CONTEXT.search(x))) & ~t["text"].map(lambda x: bool(SNOWFLAKE_EXCLUDE.search(x)))
    return t


def build(day: str | None = None) -> dict[str, pd.DataFrame]:
    d = snapshot_dir("hn", day)
    out_dir = PROCESSED / "step3"
    out_dir.mkdir(parents=True, exist_ok=True)

    # mentions
    rows = []
    for f in sorted(d.glob("counts__*.json.gz")):
        _, series, tag = f.name.removesuffix(".json.gz").split("__")
        for w in load_raw(f)["data"]:
            rows.append({"series": series, "tag": tag, "month": w["window"][0][:7], "n": w["nbHits"]})
    c = pd.DataFrame(rows).groupby(["series", "tag", "month"], as_index=False)["n"].sum()
    texts = _texts(d)
    sf = texts[texts.snowflake_data_context].groupby(["type", "month"]).size().rename("n").reset_index()
    sf = sf.rename(columns={"type": "tag"})
    grid = pd.MultiIndex.from_product([["story", "comment"], [m.strftime("%Y-%m") for m in _months()]], names=["tag", "month"])
    sf = sf.set_index(["tag", "month"]).reindex(grid, fill_value=0).reset_index().assign(series="snowflake")
    c = pd.concat([c, sf[["series", "tag", "month", "n"]]])
    tot = c[c.series == "_all"].rename(columns={"n": "total"})[["tag", "month", "total"]]
    m = c[c.series != "_all"].merge(tot, on=["tag", "month"])
    wide = m.pivot_table(index=["month", "series"], columns="tag", values=["n", "total"]).reset_index()
    wide.columns = ["month", "series", "comments", "stories", "total_comments", "total_stories"]
    wide["value"] = wide["comments"] + wide["stories"]
    wide["per_100k_items"] = wide["value"] / (wide["total_comments"] + wide["total_stories"]) * 1e5
    wide["fiscal_quarter"] = wide["month"].map(lambda x: fiscal_quarter(x + "-01"))
    wide = wide[["month", "fiscal_quarter", "series", "value", "stories", "comments", "total_stories", "total_comments", "per_100k_items"]]
    wide.to_csv(out_dir / "hn_mentions_monthly.csv", index=False)

    # who is hiring
    rows = []
    for f in sorted(d.glob("hiring__*.json.gz")):
        raw = load_raw(f)
        posts = [html.unescape(re.sub(r"<[^>]+>", " ", c.get("text") or "")) for c in raw["data"].get("children", []) if c.get("text")]
        rec = {"month": raw["params"]["month"], "thread_id": raw["params"]["thread_id"], "total_posts": len(posts)}
        for k, pat in HIRING_PATTERNS.items():
            rx = re.compile(pat, re.I)
            rec[k] = sum(bool(rx.search(p)) for p in posts)
        rows.append(rec)
    h = pd.DataFrame(rows).sort_values("total_posts").drop_duplicates("month", keep="last")
    h = h.melt(id_vars=["month", "thread_id", "total_posts"], var_name="series", value_name="value")
    h["share_pct"] = h["value"] / h["total_posts"] * 100
    h["fiscal_quarter"] = h["month"].map(lambda x: fiscal_quarter(x + "-01"))
    h = h[["month", "fiscal_quarter", "series", "value", "total_posts", "share_pct", "thread_id"]].sort_values(["series", "month"])
    h.to_csv(out_dir / "hn_hiring_monthly.csv", index=False)

    texts.to_csv(out_dir / "hn_texts.csv.gz", index=False, compression="gzip")
    return {"mentions": wide, "hiring": h, "texts": texts}


def main() -> None:
    fetch()
    r = build()
    print(r["mentions"].groupby("series")["month"].agg(["min", "max", "count"]))
    print(r["hiring"].groupby("series")["month"].agg(["min", "max", "count"]))
    print(r["texts"].groupby("term").size())


if __name__ == "__main__":
    main()

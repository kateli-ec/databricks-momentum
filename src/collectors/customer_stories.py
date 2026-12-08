"""Customer-story pages per vendor, dated by first Internet Archive capture (Step 3b Part 5).

Probe and method: research/step3b_part5_probe.md, section 2.

Source: Wayback Machine CDX API (http://web.archive.org/cdx/search/cdx), one query per vendor path
prefix, `collapse=urlkey` and `filter=statuscode:200`, so each archived URL appears once with its
earliest successful capture. One raw file per prefix (paged with resumeKey), ~1 request a second.

build(): each URL is reduced to a story slug with a vendor-specific pattern (query strings, language
variants and listing/category pages dropped). Slugs are merged across the vendor's path
restructures (e.g. mongodb.com/customers/x -> /solutions/customer-case-studies/x), and a story is
dated by the earliest capture of any of its URLs. First capture is a lagged, noisy proxy for
publication: the archive crawls unevenly, and stories published before a path was first crawled
are all dated to that first crawl.

Usage: uv run python -m src.collectors.customer_stories [fetch|build]
"""
import re
import sys
import time

import pandas as pd
import requests

from src.collectors.common import PROCESSED, RAW, fiscal_quarter_end, load_raw, save_raw, snapshot_dir

SOURCE = "wayback_customer_stories"
CDX = "http://web.archive.org/cdx/search/cdx"

# entity -> (path prefixes queried, regex on the CDX urlkey that captures the story slug)
VENDORS = {
    # databricks.com/customers/<company>[/<product story>]; 2021 also /customers-4/[data-team-effect/]<company>.
    # The customers/ prefix query also returns the customers-4/ URLs.
    "DBX": (["databricks.com/customers/"],
            r"^com,databricks\)/customers(?:-\d+)?/(?:data-team-effect/)?([a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)?)$"),
    # Snowflake moved stories three times: resources.snowflake.com/case-study/<title> (2019-23),
    # /en/why-snowflake/customers/{all-customers,archive}/case-study/<slug> (2023-24),
    # /en/customers/all-customers/case-study/<slug> (2024-), plus a few /customers/<slug> pages.
    "SNOW": (["snowflake.com/customers/", "snowflake.com/en/customers/all-customers/case-study/",
              "snowflake.com/en/why-snowflake/customers/", "resources.snowflake.com/case-study/"],
             r"^com,snowflake(?:,resources)?\)/(?:en/customers/all-customers/case-study|"
             r"en/why-snowflake/customers/(?:all-customers|archive)/case-study|case-study|customers)/([a-z0-9][a-z0-9-]*)$"),
    "MDB": (["mongodb.com/customers/", "mongodb.com/solutions/customer-case-studies/"],
            r"^com,mongodb\)/(?:customers|solutions/customer-case-studies)/([a-z0-9][a-z0-9-]*)$"),
    "DDOG": (["datadoghq.com/case-studies/"],
             r"^com,datadoghq\)/case-studies/([a-z0-9][a-z0-9-]*)$"),
    "ESTC": (["elastic.co/customers/"],
             r"^co,elastic\)/customers/([a-z0-9][a-z0-9-]*)$"),
    "CFLT": (["confluent.io/customers/"],
             r"^io,confluent\)/customers/([a-z0-9][a-z0-9-]*)$"),
}
# Vendors whose old path used long title slugs, re-posted under short slugs after a restructure.
TITLE_SLUG_VENDORS = ["SNOW"]
# listing, filter and programme pages under the same paths (not individual stories)
NOT_STORIES = {"index", "page", "all-customers", "case-study", "case-studies", "video", "videos", "industry",
               "industries", "solutions", "featured", "search", "filter", "tag", "tags", "category",
               "gen-ai", "your-ai", "champions-program", "solutions-accelerator"}
# Flag a quarter whose count is >= 3x the median of the four quarters either side (itself excluded)
# and at least 10: a sign of a URL restructure or an archive crawl burst rather than publication.
JUMP_RATIO, JUMP_MIN, JUMP_WINDOW = 3.0, 10, 4


def _cdx(prefix: str) -> list[list[str]]:
    rows, key = [], None
    while True:
        p = {"url": prefix, "matchType": "prefix", "output": "json", "fl": "urlkey,timestamp,original,statuscode",
             "collapse": "urlkey", "filter": "statuscode:200", "limit": "5000", "showResumeKey": "true"}
        if key:
            p["resumeKey"] = key
        r = None
        for i in range(5):
            try:
                r = requests.get(CDX, params=p, timeout=180)
                if r.status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(10 * (i + 1))
        if r is None or r.status_code != 200:
            raise RuntimeError(f"CDX failed for {prefix}")
        d = r.json()[1:] if r.text.strip() else []
        key = None
        if len(d) >= 2 and d[-2] == []:
            key, d = d[-1][0], d[:-2]
        rows += d
        time.sleep(1.0)
        if not key:
            return rows


def fetch() -> None:
    out = snapshot_dir(SOURCE)
    for ent, (prefixes, _) in VENDORS.items():
        for pre in prefixes:
            name = out / f"{ent}_{re.sub(r'[^a-z0-9]+', '_', pre).strip('_')}.json.gz"
            if name.exists():
                continue
            rows = _cdx(pre)
            save_raw(name, CDX, {"fields": ["urlkey", "timestamp", "original", "statuscode"], "rows": rows},
                     {"url": pre, "matchType": "prefix", "collapse": "urlkey", "filter": "statuscode:200"})
            print(ent, pre, len(rows))


def stories() -> pd.DataFrame:
    """One row per (vendor, story slug) with its earliest capture."""
    rows = []
    for f in sorted((RAW / SOURCE).glob("*/*.json.gz")):
        ent = f.name.split("_")[0]
        pat = re.compile(VENDORS[ent][1])
        for urlkey, ts, original, _ in load_raw(f)["data"]["rows"]:
            m = pat.match(urlkey.split("?")[0].rstrip("/"))
            if not m or m.group(1) in NOT_STORIES:
                continue
            rows.append({"entity": ent, "slug": m.group(1), "first_capture": pd.Timestamp(ts[:8]), "url": original})
    df = pd.DataFrame(rows).sort_values("first_capture")
    df = df.drop_duplicates(["entity", "slug"], keep="first").reset_index(drop=True)
    df["merged_from"] = None
    for ent in TITLE_SLUG_VENDORS:
        # A short slug on the new path (e.g. "kfc") that leads an older long-title slug
        # ("kfc-enhances-data-sharing-...") is the same story re-posted: keep the older date.
        g = df[df.entity == ent]
        longs = g[g.slug.str.count("-") >= 4]
        drop = []
        for i, r in g.iterrows():
            older = longs[longs.slug.str.startswith(r.slug + "-") & (longs.first_capture < r.first_capture)]
            if len(older):
                drop.append(i)
                df.loc[older.index[0], "merged_from"] = r.slug
        df = df.drop(index=drop)
    return df.reset_index(drop=True)


def _quarterly(st: pd.DataFrame, key: str, metric: str, asof: pd.Timestamp) -> list[dict]:
    """New items (first capture of `key`) per fiscal quarter, with censoring and jump flags."""
    first = st.sort_values("first_capture").drop_duplicates(["entity", key])
    out = []
    for ent, g in first.groupby("entity"):
        first_crawl = g.first_capture.min()
        q = g.groupby("quarter_end").size()
        idx = pd.Index([fiscal_quarter_end(d) for d in pd.date_range(first_crawl.replace(day=1), asof, freq="MS")]).unique()
        q = q.reindex(idx, fill_value=0)
        for i, (qe, v) in enumerate(q.items()):
            others = pd.concat([q.iloc[max(0, i - JUMP_WINDOW):i], q.iloc[i + 1:i + 1 + JUMP_WINDOW]]).median()
            notes = [f"first archive capture; vendor first crawl {first_crawl:%Y-%m-%d}"]
            if fiscal_quarter_end(first_crawl) == qe:
                notes.append("left-censored: items published before the first crawl are dated here")
            if v >= JUMP_MIN and v >= JUMP_RATIO * max(others, 1):
                notes.append(f"jump flag: {int(v)} vs median {others:g} (restructure or crawl burst possible)")
            if qe == asof:
                notes.append("partial quarter")
            out.append({"entity": ent, "quarter_end": qe.date(), "metric": metric, "value": int(v),
                        "notes": "; ".join(notes)})
    return out


def build() -> pd.DataFrame:
    st = stories()
    st["company"] = st.slug.str.split("/").str[0]
    st["quarter_end"] = st.first_capture.map(fiscal_quarter_end)
    asof = fiscal_quarter_end(pd.Timestamp.today())
    df = pd.DataFrame(_quarterly(st, "slug", "new_customer_stories", asof)
                      + _quarterly(st, "company", "new_customer_names", asof))
    cum = df.copy()
    cum["value"] = cum.groupby(["entity", "metric"]).value.cumsum()
    cum["metric"] = cum.metric.str.replace("new_", "cumulative_")
    cum["notes"] = "running sum of the new_ series"
    df = pd.concat([df, cum]).sort_values(["entity", "metric", "quarter_end"])
    (PROCESSED / "step3b").mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "step3b" / "customer_stories_quarterly.csv", index=False)
    st.to_csv(PROCESSED / "step3b" / "customer_stories_slugs.csv", index=False)
    return df


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("fetch", "all"):
        fetch()
    if step in ("build", "all"):
        b = build()
        print(b[b.metric == "new_customer_stories"].pivot(index="quarter_end", columns="entity", values="value").to_string())

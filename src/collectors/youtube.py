"""YouTube uploads mentioning Databricks (and Snowflake as the comp), by Databricks fiscal quarter.

Signal M10 and dashboard item D5 in research/step3_candidates.md.

Method
- One search per fiscal quarter per term (type=video, publishedAfter/Before = the quarter),
  keeping the top 50 videos by relevance.
- Upload counts are NOT usable: `validate()` paged through two whole quarters. The
  `totalResults` estimate was 2,803 and 9,487, paging stopped after 300 and 402 results, and
  only 12 and 86 of those mention Databricks in the title or description. So YouTube is used
  for the dashboard only: categories and comment sentiment of the relevant videos in each
  quarter's top 50 (`mentions` = the term appears in the full title or description).
- videos.list adds channel, duration and view counts for the top-50 sample, used for the
  category labels and to separate Databricks' own channel from third parties.
- Comments for the sample come later (commentThreads, 1 unit per call).

Quota: the free key has 10,000 units a day; a search costs 100, videos.list costs 1.
The collector is resumable: a quarter already saved on any day is not fetched again, and a
search stops cleanly when the quota is exhausted (HTTP 403 quotaExceeded).

Usage: uv run python -m src.collectors.youtube [search|validate|build]
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, RAW, ROOT, fiscal_quarter, load_raw, save_raw, snapshot_dir

load_dotenv(ROOT / ".env")

API = "https://www.googleapis.com/youtube/v3"
TERMS = {
    "databricks": "databricks",
    # "snowflake" alone returns weather and crafts; the data context words keep it to the company.
    "snowflake": "snowflake data warehouse|snowflake sql|snowflake data cloud|snowpark",
}
FIRST_Q_START = pd.Timestamp("2015-02-01")  # Q1 FY16
LAST_Q_END = pd.Timestamp("2026-10-31")  # Q3 FY27, the last complete quarter
DATABRICKS_CHANNELS = {"Databricks"}  # official channel title(s); matched on channelTitle


class QuotaExceeded(Exception):
    pass


def quarters() -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    starts = pd.date_range(FIRST_Q_START, LAST_Q_END, freq="3MS")
    return [(s, s + pd.offsets.MonthEnd(3)) for s in starts]


def _get(endpoint: str, params: dict) -> dict:
    p = dict(params, key=os.environ["YOUTUBE_API_KEY"])
    r = requests.get(f"{API}/{endpoint}", params=p, timeout=60)
    if r.status_code == 403 and "quota" in r.text.lower():
        raise QuotaExceeded(r.json().get("error", {}).get("message", "")[:200])
    r.raise_for_status()
    return r.json()


def _raw_name(term: str, start: pd.Timestamp, page: int = 0) -> str:
    return f"search_{term}_{start:%Y-%m}" + (f"_p{page}" if page else "") + ".json.gz"


def _existing(name: str) -> Path | None:
    hits = sorted((RAW / "youtube").glob(f"*/{name}"))
    return hits[-1] if hits else None


def _search(term: str, start, end, page_token=None) -> dict:
    params = {
        "part": "snippet", "type": "video", "maxResults": 50, "q": TERMS[term],
        "publishedAfter": f"{start:%Y-%m-%d}T00:00:00Z",
        "publishedBefore": f"{end + pd.Timedelta(days=1):%Y-%m-%d}T00:00:00Z",
    }
    if page_token:
        params["pageToken"] = page_token
    return params, _get("search", params)


def _videos(ids: list[str]) -> dict:
    params = {"part": "snippet,statistics,contentDetails", "id": ",".join(ids), "maxResults": 50}
    return params, _get("videos", params)


def search(terms=("databricks", "snowflake")) -> None:
    out = snapshot_dir("youtube")
    for term in terms:
        for start, end in quarters():
            name = _raw_name(term, start)
            if _existing(name):
                continue
            try:
                params, res = _search(term, start, end)
                ids = [i["id"]["videoId"] for i in res.get("items", []) if "videoId" in i.get("id", {})]
                vparams, vres = _videos(ids) if ids else ({}, {"items": []})
            except QuotaExceeded as e:
                print(f"quota exhausted at {term} {start:%Y-%m}: {e}")
                return
            save_raw(out / name, f"{API}/search", res, {k: v for k, v in params.items()})
            save_raw(out / name.replace("search_", "videos_"), f"{API}/videos", vres, vparams)
            print(term, f"{start:%Y-%m}", res["pageInfo"]["totalResults"], len(ids))


def validate(term="databricks", starts=("2016-02-01", "2020-02-01")) -> None:
    """Page through whole quarters to compare the totalResults estimate with an actual count."""
    out = snapshot_dir("youtube")
    for s in starts:
        start = pd.Timestamp(s)
        end = start + pd.offsets.MonthEnd(3)
        token, page = None, 1
        while True:
            name = f"validate_{term}_{start:%Y-%m}_p{page}.json.gz"
            if _existing(name):
                res = load_raw(_existing(name))["data"]
            else:
                try:
                    params, res = _search(term, start, end, token)
                except QuotaExceeded as e:
                    print("quota exhausted during validation:", e)
                    return
                save_raw(out / name, f"{API}/search", res, params)
            token = res.get("nextPageToken")
            if not token or page >= 12:
                break
            page += 1


def _mentions(term: str, v: dict) -> bool:
    text = (v["snippet"]["title"] + " " + v["snippet"].get("description", "")).lower()
    if term == "databricks":
        return "databricks" in text
    return "snowflake" in text and any(w in text for w in ("data", "sql", "warehouse", "snowpark", "cloud"))


def build() -> pd.DataFrame:
    rows, vids = [], []
    for f in sorted((RAW / "youtube").glob("*/search_*.json.gz")):
        raw = load_raw(f)
        term = f.name.split("_")[1]
        start = pd.Timestamp(raw["params"]["publishedAfter"][:10])
        vf = f.with_name(f.name.replace("search_", "videos_"))
        vitems = load_raw(vf)["data"].get("items", []) if vf.exists() else []
        own = sum(v["snippet"]["channelTitle"] in DATABRICKS_CHANNELS for v in vitems)
        ment = sum(_mentions(term, v) for v in vitems)
        rows.append({
            "quarter_start": start.date(), "fiscal_quarter": fiscal_quarter(start), "term": term,
            "total_results_estimate": raw["data"]["pageInfo"]["totalResults"],
            "sample_n": len(vitems), "sample_mentions": ment, "sample_own_channel": own,
            "retrieved_at": raw["retrieved_at"],
        })
        for v in vitems:
            sn, st = v["snippet"], v.get("statistics", {})
            vids.append({
                "video_id": v["id"], "term": term, "fiscal_quarter": fiscal_quarter(start),
                "published_at": sn["publishedAt"], "channel_id": sn["channelId"],
                "channel_title": sn["channelTitle"], "title": sn["title"],
                "description": sn.get("description", "")[:2000],
                "duration": v.get("contentDetails", {}).get("duration"),
                "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                "comments": int(st.get("commentCount", 0)),
                "own_channel": sn["channelTitle"] in DATABRICKS_CHANNELS,
                "mentions": _mentions(term, v),
            })
    q = pd.DataFrame(rows).drop_duplicates(["term", "quarter_start"], keep="last").sort_values(["term", "quarter_start"])
    v = pd.DataFrame(vids).drop_duplicates(["term", "video_id"])
    d = PROCESSED / "step3"
    d.mkdir(parents=True, exist_ok=True)
    q.to_csv(d / "youtube_quarterly.csv", index=False)
    v.to_csv(d / "youtube_videos_sample.csv", index=False)
    val = []
    for term_start in sorted({tuple(p.name.split("_")[1:3]) for p in (RAW / "youtube").glob("*/validate_*.json.gz")}):
        pages = sorted((RAW / "youtube").glob(f"*/validate_{term_start[0]}_{term_start[1]}_p*.json.gz"))
        data = [load_raw(p)["data"] for p in pages]
        ids = {i["id"]["videoId"] for dd in data for i in dd.get("items", []) if "videoId" in i["id"]}
        val.append({"term": term_start[0], "quarter_start": term_start[1], "pages": len(pages),
                    "estimate_first_page": data[0]["pageInfo"]["totalResults"], "actual_unique_ids": len(ids),
                    "exhausted": "nextPageToken" not in data[-1]})
    if val:
        pd.DataFrame(val).to_csv(d / "youtube_estimate_validation.csv", index=False)
    return q


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "search"
    {"search": lambda: search(("databricks",)), "search_all": search, "validate": validate, "build": build}[cmd]()

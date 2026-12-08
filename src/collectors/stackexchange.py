"""Collect Stack Overflow question counts per tag per Databricks fiscal quarter (M9).

Source: Stack Exchange API v2.3, /questions with filter=total (returns only the count of
questions created in the window that carry the tag). Counts cover questions that still exist:
deleted questions are not counted, which lowers older counts slightly.

Granularity is the fiscal quarter, not the month: without an API key the quota is 300 requests
per day per IP, and 12 series x 51 quarters already needs ~610 requests. The collector is
resumable: one raw file per (series, quarter), existing files are skipped, and it stops when the
quota runs low. Series are fetched in priority order so a partial run is still useful.

Raw: data/raw/stackexchange/<date>/<series>__<quarter_start>.json.gz
Processed: data/processed/step3/stackexchange_quarterly.csv
    fiscal_quarter, quarter_start, quarter_end, series, value, total_questions, share_pct

Usage: uv run python -m src.collectors.stackexchange
"""
import time
from datetime import datetime, timezone

import pandas as pd
import requests

from src.collectors.common import PROCESSED, RAW, fiscal_quarter, load_raw, save_raw, snapshot_dir

API = "https://api.stackexchange.com/2.3/questions"
# Priority order: denominator, Databricks tags, main comps, then the rest.
SERIES = [
    "_total",
    "databricks",
    "azure-databricks",
    "snowflake-cloud-data-platform",
    "google-bigquery",
    "delta-lake",
    "pyspark",
    "apache-spark",
    "mongodb",
    "elasticsearch",
    "apache-kafka",
    "datadog",
]
FIRST_Q_START = pd.Timestamp("2014-02-01")  # Q1 FY15
LAST_Q_END = pd.Timestamp("2026-10-31")  # Q3 FY27, last complete fiscal quarter


def quarters() -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    starts = pd.date_range(FIRST_Q_START, LAST_Q_END, freq="3MS")
    return [(s, s + pd.DateOffset(months=3)) for s in starts]  # [start, next start)


def _epoch(ts: pd.Timestamp) -> int:
    return int(ts.tz_localize("UTC").timestamp())


def _path(day_dir, series: str, start: pd.Timestamp):
    return day_dir / f"{series}__{start:%Y-%m-%d}.json.gz"


def _existing(series: str, start: pd.Timestamp) -> bool:
    return any((RAW / "stackexchange").glob(f"*/{series}__{start:%Y-%m-%d}.json.gz"))


def fetch(day: str | None = None, min_quota: int = 5) -> int:
    """Fetch missing (series, quarter) counts. Returns the number of requests made."""
    d = snapshot_dir("stackexchange", day)
    n = 0
    for series in SERIES:
        for start, nxt in quarters():
            if _existing(series, start):
                continue
            params = {"site": "stackoverflow", "fromdate": _epoch(start), "todate": _epoch(nxt) - 1, "filter": "total"}
            if series != "_total":
                params["tagged"] = series
            r = requests.get(API, params=params, timeout=60)
            n += 1
            body = r.json()
            if r.status_code != 200 or "total" not in body:
                # throttle_violation or quota exhausted: stop cleanly, resume another day
                print(f"stopped at {series} {start:%Y-%m-%d}: {r.status_code} {body.get('error_name')} {body.get('error_message')}")
                return n
            save_raw(_path(d, series, start), r.url, body, {**params, "quarter_start": f"{start:%Y-%m-%d}"})
            if "backoff" in body:
                time.sleep(int(body["backoff"]) + 1)
            time.sleep(0.2)
    return n


def build() -> pd.DataFrame:
    rows = []
    for f in sorted((RAW / "stackexchange").glob("*/*.json.gz")):
        series, qs = f.name.removesuffix(".json.gz").split("__")
        rows.append({"series": series, "quarter_start": qs, "value": load_raw(f)["data"]["total"]})
    df = pd.DataFrame(rows).drop_duplicates(["series", "quarter_start"], keep="last")
    tot = df[df.series == "_total"][["quarter_start", "value"]].rename(columns={"value": "total_questions"})
    out = df[df.series != "_total"].merge(tot, on="quarter_start", how="left")
    out["share_pct"] = out["value"] / out["total_questions"] * 100
    qs = pd.to_datetime(out["quarter_start"])
    out["quarter_end"] = (qs + pd.DateOffset(months=3) - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
    out["fiscal_quarter"] = qs.map(fiscal_quarter)
    out = out[["fiscal_quarter", "quarter_start", "quarter_end", "series", "value", "total_questions", "share_pct"]]
    out = out.sort_values(["series", "quarter_start"])
    p = PROCESSED / "step3" / "stackexchange_quarterly.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(p, index=False)
    return out


def main() -> None:
    n = fetch()
    df = build()
    print(f"requests this run: {n}")
    print(df.groupby("series")["quarter_start"].agg(["min", "max", "count"]))


if __name__ == "__main__":
    main()

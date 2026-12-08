"""npm daily downloads for Databricks and peer client libraries (candidate M5).

The npm downloads API serves at most 18 months per request, so history is paged in
calendar-year chunks. npm publishes no free all-registry total by day, so the deflator is
share of voice within the peer set (documented in research/step3_candidates.md).

Usage: uv run python -m src.collectors.npm
"""
import time
from datetime import date
from urllib.parse import quote

import pandas as pd
import requests

from src.collectors.common import PROCESSED, fiscal_quarter, load_raw, save_raw, snapshot_dir

PACKAGES = {
    "@databricks/sql": "Databricks",
    "snowflake-sdk": "Snowflake",
    "@google-cloud/bigquery": "BigQuery",
    "mongodb": "MongoDB",
    "dd-trace": "Datadog",
    "@elastic/elasticsearch": "Elastic",
    "kafkajs": "Confluent",
}
START, END = date(2015, 1, 10), date(2026, 12, 4)  # npm API history begins 2015-01-10
URL = "https://api.npmjs.org/downloads/range/{start}:{end}/{pkg}"
DAY = "2026-12-05"


def _slug(pkg: str) -> str:
    return pkg.replace("@", "").replace("/", "__")


def fetch() -> None:
    d = snapshot_dir("npm", DAY)
    for pkg in PACKAGES:
        for y in range(START.year, END.year + 1):
            s, e = max(START, date(y, 1, 1)), min(END, date(y, 12, 31))
            path = d / f"{_slug(pkg)}_{y}.json.gz"
            if path.exists():
                continue
            url = URL.format(start=s, end=e, pkg=quote(pkg, safe="@/"))
            for wait in (0, 5, 15, 30, 60, 120):
                time.sleep(wait)
                r = requests.get(url, timeout=60)
                if r.status_code != 429:
                    break
            if r.status_code == 404:  # package did not exist in this window
                save_raw(path, url, {"status": 404, "body": r.text}, {"package": pkg})
                continue
            r.raise_for_status()
            save_raw(path, url, r.json(), {"package": pkg})
            time.sleep(1.0)


def build() -> pd.DataFrame:
    d = snapshot_dir("npm", DAY)
    rows = []
    for p in sorted(d.glob("*.json.gz")):
        raw = load_raw(p)
        data = raw["data"]
        if not isinstance(data, dict) or "downloads" not in data:
            continue
        for x in data["downloads"]:
            rows.append({"package": raw["params"]["package"], "day": x["day"], "downloads": x["downloads"]})
    df = pd.DataFrame(rows).drop_duplicates(["package", "day"])
    df["day"] = pd.to_datetime(df["day"])
    # drop leading zeros before a package's first download
    first = df[df.downloads > 0].groupby("package").day.min()
    df = df[df.day >= df.package.map(first)]
    df["month"] = df.day.dt.to_period("M").dt.to_timestamp()
    m = df.groupby(["package", "month"], as_index=False).agg(downloads=("downloads", "sum"), days=("day", "nunique"))
    m["company"] = m.package.map(PACKAGES)
    m["fiscal_quarter"] = m.month.map(fiscal_quarter)
    m["complete_month"] = m.days == m.month.dt.days_in_month
    m["share_of_peers"] = m.downloads / m.groupby("month").downloads.transform("sum")
    out = PROCESSED / "step3"
    out.mkdir(parents=True, exist_ok=True)
    m.to_csv(out / "npm_monthly.csv", index=False)
    return m


if __name__ == "__main__":
    fetch()
    m = build()
    print(m.groupby("package").agg(first=("month", "min"), last=("month", "max"), n=("month", "size")))

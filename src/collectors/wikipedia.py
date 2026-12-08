"""Collect monthly English Wikipedia pageviews (human users only) for Databricks and peers (M8).

Source: Wikimedia pageviews REST API (per-article and aggregate endpoints, agent=user, monthly).
Pageviews are counted under the title that was requested, so views of a redirect (an old name)
are not added to the target article. Where an article was renamed, both titles are fetched and
summed per month (e.g. Elastic NV -> Elastic (company); Confluent, Inc. -> Confluent).

Raw: data/raw/wikipedia/<date>/<title>.json.gz and _total.json.gz
Processed: data/processed/step3/wikipedia_monthly.csv
    month, series, value (pageviews), total_views (all en.wikipedia user pageviews),
    share_per_million, fiscal_quarter

Usage: uv run python -m src.collectors.wikipedia
"""
import time
from urllib.parse import quote

import pandas as pd
import requests

from src.collectors.common import PROCESSED, fiscal_quarter, load_raw, save_raw, snapshot_dir

UA = {"User-Agent": "databricks-altdata-research/0.1 (research project; python-requests)"}
START, END = "2015070100", "2026113000"
BASE = "https://wikimedia.org/api/rest_v1/metrics/pageviews"

# series -> article titles whose views are summed: the current title, then former titles and
# name variants that now redirect to it (from the MediaWiki redirects list and move log,
# checked 2026-12-05). Redirects from acquired companies or products (MosaicML, Delta Lake ->
# Databricks; HDIV -> Datadog) are excluded so each series measures the company name only.
# Case-only variants (DataDog, Bigquery) are left out: raw file names would collide on
# case-insensitive file systems, and their views are negligible.
# Caveat: before Jul 2023 there was no Confluent company article ("Confluent" drew ~100-200 views a
# month), so the Confluent series is usable only from 2023-07.
SERIES = {
    "Databricks": ["Databricks", "Databricks,_Inc."],
    "Snowflake": ["Snowflake_Inc.", "Snowflake_Computing", "Snowflake_Inc"],
    "BigQuery": ["BigQuery", "Google_BigQuery"],
    "MongoDB_Inc": ["MongoDB_Inc.", "10gen"],
    "MongoDB_product": ["MongoDB"],
    "Datadog": ["Datadog"],
    "Elastic": ["Elastic_(company)", "Elastic_NV", "Elastic_N.V.", "Elasticsearch_(company)"],
    "Confluent": ["Confluent", "Confluent,_Inc.", "Confluent,_Inc", "Confluent_(company)"],
    "Apache_Spark": ["Apache_Spark"],
}


def _get(url: str) -> requests.Response:
    for attempt in range(6):
        r = requests.get(url, headers=UA, timeout=60)
        if r.status_code == 429:
            time.sleep(5 * (attempt + 1))
            continue
        return r
    r.raise_for_status()
    return r


def _fname(title: str) -> str:
    return title.replace("/", "_").replace(",", "").replace("(", "").replace(")", "") + ".json.gz"


def fetch(day: str | None = None) -> None:
    d = snapshot_dir("wikipedia", day)
    titles = sorted({t for ts in SERIES.values() for t in ts})
    for t in titles:
        path = d / _fname(t)
        if path.exists():
            continue
        url = f"{BASE}/per-article/en.wikipedia/all-access/user/{quote(t, safe='')}/monthly/{START}/{END}"
        r = _get(url)
        if r.status_code == 404:  # no views recorded under this title in the window
            data = {"items": [], "status": 404, "detail": r.json().get("detail", "")}
        else:
            r.raise_for_status()
            data = r.json()
        save_raw(path, url, data, {"article": t})
        time.sleep(1)
    path = d / "_total.json.gz"
    if not path.exists():
        url = f"{BASE}/aggregate/en.wikipedia/all-access/user/monthly/{START}/{END}"
        r = _get(url)
        r.raise_for_status()
        save_raw(path, url, r.json(), {"aggregate": "en.wikipedia"})


def build(day: str | None = None) -> pd.DataFrame:
    d = snapshot_dir("wikipedia", day)
    tot = pd.DataFrame(load_raw(d / "_total.json.gz")["data"]["items"])
    tot["month"] = pd.to_datetime(tot["timestamp"].str[:8]).dt.strftime("%Y-%m")
    tot = tot.groupby("month")["views"].sum().rename("total_views")
    rows = []
    for s, titles in SERIES.items():
        parts = []
        for t in titles:
            items = load_raw(d / _fname(t))["data"]["items"]
            if items:
                x = pd.DataFrame(items)
                x["month"] = pd.to_datetime(x["timestamp"].str[:8]).dt.strftime("%Y-%m")
                parts.append(x[["month", "views"]])
        v = pd.concat(parts).groupby("month")["views"].sum()
        v = v.reindex(tot.index, fill_value=0)  # months with no views recorded = 0
        rows.append(pd.DataFrame({"month": v.index, "series": s, "value": v.values}))
    out = pd.concat(rows).merge(tot.reset_index(), on="month")
    out["share_per_million"] = out["value"] / out["total_views"] * 1e6
    out["fiscal_quarter"] = out["month"].map(lambda m: fiscal_quarter(m + "-01"))
    p = PROCESSED / "step3" / "wikipedia_monthly.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(p, index=False)
    return out


def main() -> None:
    fetch()
    df = build()
    print(df.groupby("series")["month"].agg(["min", "max", "count"]))


if __name__ == "__main__":
    main()

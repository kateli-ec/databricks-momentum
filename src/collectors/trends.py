"""Google Trends search interest by Knowledge Graph topic (candidate M11).

Topics, not words: the word "snowflake" is dominated by weather. IDs were found with
pytrends suggestions() on 2026-12-05:
  Databricks /m/0120wgnc (software company)      Snowflake /g/11b8krtt2g (software company)
  BigQuery /m/0g5s7gf (topic)                    MongoDB Inc. /m/0gyv7_f (software company)
  Datadog /m/0wfvvyq (software company)          Elastic /g/11h0_6t28s (software company)
  Confluent /g/11fy1ysplq (IT company)

Trends rescales each request so its peak = 100, and allows five terms per request. Every
group includes Databricks, so groups are chained onto group 1's scale by the ratio of
Databricks values (months where Databricks is zero in either group are not used for the ratio).
Timeframe "all" returns monthly values from 2004-01, worldwide.
pytrends is unofficial and rate-limited; on repeated HTTP 429 the collector stops.

Usage: uv run python -m src.collectors.trends
"""
import time

import pandas as pd
from pytrends.request import TrendReq

from src.collectors.common import PROCESSED, fiscal_quarter, load_raw, save_raw, snapshot_dir

TOPICS = {
    "Databricks": "/m/0120wgnc", "Snowflake": "/g/11b8krtt2g", "BigQuery": "/m/0g5s7gf",
    "MongoDB": "/m/0gyv7_f", "Datadog": "/m/0wfvvyq", "Elastic": "/g/11h0_6t28s", "Confluent": "/g/11fy1ysplq",
}
GROUPS = [["Databricks", "Snowflake", "BigQuery", "MongoDB", "Datadog"], ["Databricks", "Elastic", "Confluent"]]
DAY = "2026-12-05"
SOURCE = "https://trends.google.com/trends/api/widgetdata/multiline (via pytrends interest_over_time)"


def fetch() -> None:
    d = snapshot_dir("trends", DAY)
    pt = TrendReq(hl="en-US", tz=0, timeout=(10, 30))
    for i, g in enumerate(GROUPS, 1):
        path = d / f"group{i}.json.gz"
        if path.exists():
            continue
        mids = [TOPICS[n] for n in g]
        for attempt, wait in enumerate((0, 30, 90, 180)):
            time.sleep(wait)
            try:
                pt.build_payload(mids, timeframe="all", geo="")
                df = pt.interest_over_time()
                break
            except Exception as e:  # pytrends raises TooManyRequestsError / ResponseError on 429
                if attempt == 3:
                    raise RuntimeError(f"Google Trends failed for group {i}: {e!r}") from e
        records = [{"date": str(ix.date()), **{k: (bool(v) if k == "isPartial" else int(v)) for k, v in row.items()}}
                   for ix, row in df.iterrows()]
        save_raw(path, SOURCE, records, {"topics": dict(zip(g, mids)), "timeframe": "all", "geo": "worldwide",
                                         "hl": "en-US", "tz": 0})
        time.sleep(10)


def build() -> pd.DataFrame:
    d = snapshot_dir("trends", DAY)
    chained = None
    for i, g in enumerate(GROUPS, 1):
        raw = load_raw(d / f"group{i}.json.gz")
        df = pd.DataFrame(raw["data"]).set_index("date")
        inv = {v: k for k, v in raw["params"]["topics"].items()}
        partial = df.pop("isPartial") if "isPartial" in df else None
        df = df.rename(columns=inv)
        if chained is None:
            chained = df.copy()
            chained["isPartial"] = partial
            continue
        both = (chained["Databricks"] > 0) & (df["Databricks"] > 0)
        k = chained.loc[both, "Databricks"].sum() / df.loc[both, "Databricks"].sum()
        for c in df.columns:
            if c != "Databricks":
                chained[c] = df[c] * k
    long = chained.drop(columns="isPartial").reset_index().melt(id_vars="date", var_name="company", value_name="interest")
    long["date"] = pd.to_datetime(long["date"])
    long["is_partial_month"] = long.date.map(chained["isPartial"].rename(index=pd.to_datetime).to_dict()).fillna(False)
    long["fiscal_quarter"] = long.date.map(fiscal_quarter)
    long["share_of_peers"] = long.interest / long.groupby("date").interest.transform("sum")
    out = PROCESSED / "step3"
    out.mkdir(parents=True, exist_ok=True)
    long.rename(columns={"date": "month"}).to_csv(out / "trends_monthly.csv", index=False)
    return long


if __name__ == "__main__":
    fetch()
    long = build()
    print(long.pivot(index="date", columns="company", values="interest").iloc[::24].round(1))
    print(long.pivot(index="date", columns="company", values="interest").tail(4).round(1))

"""Collect quarterly revenue for public comps from SEC EDGAR XBRL company facts.

Saves the raw companyfacts JSON per company (immutable snapshot with source URL and retrieval
time) to data/raw/edgar/<date>/, then builds data/processed/comps_revenue_quarterly.csv:
one row per company-quarter with revenue, run-rate (x4), YoY and QoQ growth.

Q4 is not filed as a standalone quarter (it sits inside the 10-K), so it is derived as
fiscal-year revenue minus Q1-Q3 and flagged `derived_q4`.

Usage: uv run python -m src.collectors.edgar
"""
import gzip
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

COMPANIES = {
    # ticker: (CIK, name, fiscal year end)
    "SNOW": ("0001640147", "Snowflake", "Jan"),
    "MDB": ("0001441816", "MongoDB", "Jan"),
    "DDOG": ("0001561550", "Datadog", "Dec"),
    "ESTC": ("0001707753", "Elastic", "Apr"),
    "TDC": ("0000816761", "Teradata", "Dec"),
    "CFLT": ("0001699838", "Confluent", "Dec"),
    "PLTR": ("0001321655", "Palantir", "Dec"),
    "CLDR": ("0001535379", "Cloudera", "Jan"),
}
TAGS = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"]
URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"


def fetch(snapshot_dir: Path) -> dict:
    ua = os.environ["SEC_USER_AGENT"]
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for t, (cik, _, _) in COMPANIES.items():
        url = URL.format(cik=cik)
        r = requests.get(url, headers={"User-Agent": ua}, timeout=60)
        r.raise_for_status()
        payload = {"source_url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(), "data": r.json()}
        (snapshot_dir / f"{t}.json.gz").write_bytes(gzip.compress(json.dumps(payload).encode()))
        out[t] = payload
    return out


def quarterly(t: str, facts: dict) -> pd.DataFrame:
    g = facts["facts"].get("us-gaap", {})
    qs, ys = {}, {}
    for tag in TAGS:  # first tag wins for a given period end
        for x in g.get(tag, {}).get("units", {}).get("USD", []):
            if "start" not in x:
                continue
            s, e = date.fromisoformat(x["start"]), date.fromisoformat(x["end"])
            days = (e - s).days
            if 80 <= days <= 100:
                qs.setdefault(e, (s, x["val"], tag))
            elif 350 <= days <= 380:
                ys.setdefault(e, (s, x["val"], tag))
    rows = [{"end": e, "revenue": v, "tag": tag, "derived_q4": False} for e, (s, v, tag) in qs.items()]
    for e, (s, v, tag) in ys.items():
        if any(abs((e - q).days) <= 7 for q in qs):
            continue
        inyr = [qv for q, (qs_, qv, _) in qs.items() if s < q < e]
        if len(inyr) == 3:
            rows.append({"end": e, "revenue": v - sum(inyr), "tag": tag, "derived_q4": True})
    d = pd.DataFrame(rows).sort_values("end").reset_index(drop=True)
    d["ticker"], d["company"] = t, COMPANIES[t][1]
    d["end"] = pd.to_datetime(d["end"])
    d["run_rate_usd_m"] = d.revenue * 4 / 1e6
    # YoY: match the quarter ending ~1 year earlier (+/- 10 days)
    prev = {e: v for e, v in zip(d.end, d.revenue)}
    def yoy(row):
        target = row.end - pd.DateOffset(years=1)
        c = [v for e, v in prev.items() if abs((e - target).days) <= 10]
        return (row.revenue / c[0] - 1) * 100 if c and c[0] else None
    d["yoy_pct"] = d.apply(yoy, axis=1)
    d["qoq_pct"] = d.revenue.pct_change() * 100
    return d


def build(payloads: dict) -> pd.DataFrame:
    frames = [quarterly(t, p["data"]) for t, p in payloads.items()]
    out = pd.concat(frames)
    out["source_url"] = out.ticker.map(lambda t: URL.format(cik=COMPANIES[t][0]))
    return out[["ticker", "company", "end", "revenue", "run_rate_usd_m", "yoy_pct", "qoq_pct", "derived_q4", "tag", "source_url"]]


if __name__ == "__main__":
    snap = ROOT / "data" / "raw" / "edgar" / date.today().isoformat()
    payloads = fetch(snap)
    q = build(payloads)
    dest = ROOT / "data" / "processed" / "comps_revenue_quarterly.csv"
    q.to_csv(dest, index=False, date_format="%Y-%m-%d", float_format="%.4f")
    print(f"snapshots -> {snap.relative_to(ROOT)}; {len(q)} rows -> {dest.relative_to(ROOT)}")
    print(q.groupby("ticker").agg(n=("end", "size"), first=("end", "min"), last=("end", "max"),
                                  last_rr=("run_rate_usd_m", "last"), last_yoy=("yoy_pct", "last")).round(1))

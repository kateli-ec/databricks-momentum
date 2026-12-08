"""Year-end run-rate history for Databricks and public peers, plus share of a defined peer set.

Run-rate = quarterly revenue x 4 for the last fiscal quarter ending on or before each calendar
year-end (+ up to 31 days, so January fiscal year-ends count for the prior calendar year).
Databricks uses the rebuilt run-rate path (data/processed/step2/databricks_quarterly.csv, median), with the same
rule: the last fiscal quarter ending on or before Jan 31 of the next year. For 2026 that is Jul 31 2026, the last
observed quarter (later rows are the forecast). This keeps the chart on the same basis as the rest of the dashboards.

The peer set changes over time: Snowflake's filings start in 2019, Cloudera stops after 2020 (taken private) and
Confluent after 2025 (acquired). Exits lift every remaining company's share.

Share is computed over the data-platform peer set only (PEER_SET). Hyperscaler data products
(BigQuery, Redshift, Fabric) are not disclosed and are therefore excluded; Datadog and Palantir
are adjacent read-across, shown but not in the share.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LAST_OBSERVED = pd.Timestamp("2026-07-31")
PEER_SET = ["Databricks", "Snowflake", "Teradata", "MongoDB", "Confluent", "Elastic", "Cloudera"]

def build() -> pd.DataFrame:
    q = pd.read_csv(ROOT / "data/processed/comps_revenue_quarterly.csv", parse_dates=["end"])
    rows = []
    for year in range(2018, 2027):
        cutoff = pd.Timestamp(f"{year+1}-01-31") if year < 2026 else pd.Timestamp("2026-12-31")
        for t, g in q.groupby("company"):
            g = g[(g.end <= cutoff) & (g.end > cutoff - pd.Timedelta(days=120))]
            if len(g):
                r = g.sort_values("end").iloc[-1]
                rows.append(dict(year=year, company=t, period_end=r.end.date(), run_rate_usd_m=round(r.run_rate_usd_m, 1),
                                 yoy_pct=round(r.yoy_pct, 1) if pd.notna(r.yoy_pct) else None, basis="SEC EDGAR quarterly revenue x4", source_url=r.source_url))
    db = pd.read_csv(ROOT / "data/processed/step2/databricks_quarterly.csv", parse_dates=["period_end"])
    db = db[db.period_end <= LAST_OBSERVED]
    for year in range(2018, 2027):
        cutoff = min(pd.Timestamp(f"{year+1}-01-31"), LAST_OBSERVED)
        g = db[(db.period_end <= cutoff) & (db.period_end > cutoff - pd.Timedelta(days=120))]
        if len(g):
            r = g.sort_values("period_end").iloc[-1]
            rows.append(dict(year=year, company="Databricks", period_end=r.period_end.date(), run_rate_usd_m=round(r.rr_p50, 1),
                             yoy_pct=round(r.yoy_pct_p50, 1) if pd.notna(r.yoy_pct_p50) else None,
                             basis="Rebuilt run-rate (median of the reconstruction)", source_url="data/processed/step2/databricks_quarterly.csv"))
    d = pd.DataFrame(rows)
    d["in_peer_set"] = d.company.isin(PEER_SET)
    tot = d[d.in_peer_set].groupby("year").run_rate_usd_m.transform("sum")
    d.loc[d.in_peer_set, "peer_share_pct"] = (d.loc[d.in_peer_set, "run_rate_usd_m"] / tot * 100).round(1)
    return d.sort_values(["year", "run_rate_usd_m"], ascending=[True, False])

if __name__ == "__main__":
    d = build()
    d.to_csv(ROOT / "data/processed/peer_runrate_annual.csv", index=False)
    d.to_csv(ROOT / "site/step1_data/peer_runrate_annual.csv", index=False)
    print(d.pivot(index="year", columns="company", values="peer_share_pct").round(0).to_string())
    print(d.pivot(index="year", columns="company", values="run_rate_usd_m").round(0).to_string())

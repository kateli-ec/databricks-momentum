"""Growth at equal scale: YoY growth in the first fiscal quarter each company's run-rate reached $1B, $2B, ... $7B.

Comps (Snowflake, Datadog, MongoDB, Elastic): quarterly revenue x 4 from SEC filings (comps_revenue_quarterly.csv).
Databricks: the rebuilt run-rate path (data/processed/step2/databricks_quarterly.csv, median rr_p50 and yoy_pct_p50),
observed quarters only (through Jul 31 2026; later rows are the forecast). Using the rebuild, not the headline floors,
keeps this chart on the same basis as the rest of the dashboards.

Writes data/processed/growth_at_scale.csv and the dashboard copy site/step1_data/growth_at_scale.csv.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COMPS = ["SNOW", "DDOG", "MDB", "ESTC"]
THRESHOLDS = range(1, 8)  # $B
LAST_OBSERVED = pd.Timestamp("2026-07-31")


def first_crossing(df, rr_col, yoy_col, label, basis):
    rows = []
    for b in THRESHOLDS:
        hit = df[df[rr_col] >= b * 1000].sort_values("end")
        if len(hit):
            r = hit.iloc[0]
            rows.append(dict(threshold=f"${b}B", company=label, quarter=r.end.date(), run_rate_m=round(r[rr_col]),
                             yoy_pct=round(r[yoy_col], 1) if pd.notna(r[yoy_col]) else None, basis=basis))
    return rows


def build() -> pd.DataFrame:
    q = pd.read_csv(ROOT / "data/processed/comps_revenue_quarterly.csv", parse_dates=["end"])
    rows = []
    for t in COMPS:
        rows += first_crossing(q[q.ticker == t], "run_rate_usd_m", "yoy_pct", t, "SEC EDGAR quarterly revenue x4")
    d = pd.read_csv(ROOT / "data/processed/step2/databricks_quarterly.csv", parse_dates=["period_end"]).rename(columns={"period_end": "end"})
    d = d[d.end <= LAST_OBSERVED]
    rows += first_crossing(d, "rr_p50", "yoy_pct_p50", "Databricks", "Rebuilt run-rate (median of the reconstruction)")
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = build()
    out.to_csv(ROOT / "data/processed/growth_at_scale.csv", index=False)
    out.to_csv(ROOT / "site/step1_data/growth_at_scale.csv", index=False)
    print(out.pivot(index="threshold", columns="company", values="yoy_pct").to_string())

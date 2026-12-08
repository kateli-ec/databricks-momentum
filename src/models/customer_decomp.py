"""Step 3b Part 1: split YoY growth into existing-customer and new-customer parts
(research/step3b_customer_plan.md, written before this ran).

Identity: YoY growth ~= (NRR - 1) + new-customer contribution. NRR includes churn, so the new part is
the residual. Where NRR is a floor ("above 140%") the existing part is a floor and the new part a
ceiling; where it is a ceiling the reverse; "approximately" is used as stated.

Databricks: growth from the Step 2 rebuild draws (simple YoY of the quarter-end run-rate, 4,000
draws); NRR, customer counts and $1M+/$10M+ counts from the Step 2 disclosure files.
Peers: growth from SEC revenue (simple YoY), KPIs from data/processed/step3b/peer_kpis_quarterly.csv.

Outputs (data/processed/step3b/): decomp.csv, dbx_customers.csv
Usage: uv run python -m src.models.customer_decomp
"""
import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, ROOT, fiscal_quarter

S3B = PROCESSED / "step3b"
NRR_METRICS = {"net_retention_pct", "net_expansion_rate_pct"}
BOUND = {"floor": "floor", "exact": "exact", "approx": "approx", "ceiling": "ceiling"}


def dbx_growth() -> pd.DataFrame:
    """Quarter-end simple YoY growth of the rebuilt run-rate: p10/p50/p90 and the draws themselves."""
    d = np.load(PROCESSED / "step2" / "databricks_draws.npz")
    rr = pd.DataFrame(d["disclosed"], index=pd.to_datetime(d["grid"]))
    return rr / rr.shift(12) - 1, rr


def dbx_disclosures() -> pd.DataFrame:
    m = pd.read_csv(ROOT / "research" / "step2_missing_disclosures.csv")
    m["period_end_inferred"] = pd.to_datetime(m.period_end_inferred, format="%Y-%m-%d", errors="coerce")
    m = m.dropna(subset=["period_end_inferred"])
    m["value"] = pd.to_numeric(m.value, errors="coerce")
    nrr = m[m.metric.isin(NRR_METRICS)][["statement_date", "period_end_inferred", "metric", "value", "bound", "source_url"]]
    # one NRR statement per period end: the company's own wording where several restate it
    nrr = nrr.drop_duplicates(["period_end_inferred", "value", "bound"])
    return nrr.rename(columns={"period_end_inferred": "period_end"})


def dbx_customers() -> pd.DataFrame:
    """Customer counts as disclosed (all are rounded floors or approximations)."""
    m = pd.read_csv(ROOT / "research" / "step2_missing_disclosures.csv")
    m["value"] = pd.to_numeric(m.value, errors="coerce")
    c = m[m.metric.isin(["customers_total", "customers_over_10m"])][["statement_date", "period_end_inferred", "metric", "value", "bound", "notes", "source_url"]]
    c = c.rename(columns={"period_end_inferred": "period_end"})
    g = pd.read_csv(ROOT / "data" / "ground_truth" / "arr_disclosures.csv")
    g = g[g.customers_over_1m.notna()][["announce_date", "period_end", "customers_over_1m", "source_url"]]
    g = g.rename(columns={"announce_date": "statement_date", "customers_over_1m": "value"}).assign(metric="customers_over_1m", bound="floor", notes="")
    out = pd.concat([c, g], ignore_index=True)
    out["period_end"] = pd.to_datetime(out.period_end, format="%Y-%m-%d", errors="coerce")
    out = out.dropna(subset=["period_end"])
    return out.sort_values(["metric", "period_end"]).reset_index(drop=True)


def split(g, nrr: float, bound: str) -> dict:
    """g: growth (scalar or draws array), nrr in %, bound of the NRR statement."""
    g = np.asarray(g, dtype=float)
    exist = nrr / 100 - 1
    new = g - exist
    flip = {"floor": ("floor", "ceiling"), "ceiling": ("ceiling", "floor")}.get(bound, (bound, bound))
    q = lambda a: np.percentile(a, [10, 50, 90]) if a.ndim else np.array([a, a, a])
    return {"growth_p10": q(g)[0], "growth_p50": q(g)[1], "growth_p90": q(g)[2], "existing_part": exist,
            "existing_bound": flip[0], "new_part_p50": q(new)[1], "new_part_p10": q(new)[0], "new_part_p90": q(new)[2],
            "new_bound": flip[1], "new_share_of_growth_p50": float(np.median(new / g))}


def dbx_rows() -> pd.DataFrame:
    yoy, _ = dbx_growth()
    rows = []
    for r in dbx_disclosures().itertuples():
        t = r.period_end + pd.offsets.MonthEnd(0)
        if t not in yoy.index or yoy.loc[t].isna().all():
            # calendar year-end statements (Dec) map to the nearest month in the grid
            continue
        rows.append({"entity": "DBX", "period_end": t, "fiscal_quarter": fiscal_quarter(t), "nrr": r.value,
                     "nrr_bound": r.bound, "nrr_metric": r.metric, **split(yoy.loc[t].values, r.value, r.bound),
                     "source_url": r.source_url})
    return pd.DataFrame(rows).drop_duplicates(["period_end", "nrr", "nrr_bound"])


def peer_rows() -> pd.DataFrame:
    p = S3B / "peer_kpis_quarterly.csv"
    if not p.exists():
        return pd.DataFrame()
    k = pd.read_csv(p, parse_dates=["period_end"])
    rev = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"]).sort_values(["ticker", "end"])
    rev["g"] = rev.groupby("ticker").revenue.transform(lambda s: s / s.shift(4) - 1)
    lag = rev.groupby("ticker").end.shift(4)
    rev.loc[((rev.end - lag).dt.days - 365).abs() > 20, "g"] = np.nan
    rows = []
    for r in k.dropna(subset=["nrr_value"]).itertuples():
        m = rev[(rev.ticker == r.ticker) & ((rev.end - r.period_end).dt.days.abs() <= 10)].dropna(subset=["g"])
        if m.empty:
            continue
        rows.append({"entity": r.ticker, "period_end": r.period_end, "fiscal_quarter": "", "nrr": r.nrr_value,
                     "nrr_bound": r.nrr_bound, "nrr_metric": "company definition", **split(m.g.iloc[0], r.nrr_value, r.nrr_bound),
                     "source_url": ""})
    return pd.DataFrame(rows)


def main() -> None:
    S3B.mkdir(parents=True, exist_ok=True)
    out = pd.concat([dbx_rows(), peer_rows()], ignore_index=True)
    out.to_csv(S3B / "decomp.csv", index=False)
    dbx_customers().to_csv(S3B / "dbx_customers.csv", index=False)
    print(out[["entity", "period_end", "nrr", "nrr_bound", "growth_p50", "existing_part", "new_part_p50", "new_bound",
               "new_share_of_growth_p50"]].round(3).to_string())


if __name__ == "__main__":
    main()

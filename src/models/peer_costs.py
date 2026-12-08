"""Step 3b Part 6: cost structure of the comps (descriptive; added 2026-12-06 at Kate's request).

Source: the SEC XBRL company-facts snapshots already saved by src.collectors.edgar
(data/raw/edgar/2026-12-05/<ticker>.json.gz). No new download; values exactly as filed.

For each comp: every fiscal year (duration 350-380 days) plus the trailing 12 months (TTM) to the
latest quarter (fiscal year + current year-to-date - prior year-to-date, same duration).
Lines: revenue, cost of revenue, gross profit, R&D, sales and marketing, G&A, operating income,
stock-based compensation expense (income-statement total; cash-flow add-back where that is not tagged), operating cash flow, capital expenditure
(property and equipment plus capitalised software where tagged).
Ratios to revenue: gross margin, R&D, S&M, G&A, GAAP operating margin, operating margin excluding
stock compensation (op income + SBC; an approximation of the companies' non-GAAP figure, which
also excludes other items), free-cash-flow margin (OCF - capex).
Sales efficiency: revenue added over the year / prior-year S&M.

Outputs: data/processed/step3b/peer_costs.csv (one row per company x period)
Usage: uv run python -m src.models.peer_costs
"""
import gzip
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, RAW

S3B = PROCESSED / "step3b"
SNAP = RAW / "edgar" / "2026-12-05"
COMPS = {"SNOW": "Snowflake", "MDB": "MongoDB", "DDOG": "Datadog", "ESTC": "Elastic", "CFLT": "Confluent"}
LINES = {  # tags tried in order for each period
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"],
    "cost_of_revenue": ["CostOfGoodsAndServicesSold", "CostOfRevenue"],
    "gross_profit": ["GrossProfit"],
    "rnd": ["ResearchAndDevelopmentExpense"],
    "snm": ["SellingAndMarketingExpense"],
    "gna": ["GeneralAndAdministrativeExpense"],
    "op_income": ["OperatingIncomeLoss"],
    "sbc": ["AllocatedShareBasedCompensationExpense", "ShareBasedCompensation"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex_ppe": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "capex_software": ["PaymentsToDevelopSoftware"],
}


def facts(t: str) -> dict:
    return json.loads(gzip.decompress((SNAP / f"{t}.json.gz").read_bytes()))["data"]["facts"]["us-gaap"]


def durations(f: dict, tags: list[str]) -> pd.DataFrame:
    """Duration facts for a line, latest filing per (start, end). Tags are tried in order for each
    period, so a company that switched tags keeps one continuous series."""
    parts = []
    for i, tag in enumerate(tags):
        rows = [x for x in f.get(tag, {}).get("units", {}).get("USD", []) if "start" in x]
        if rows:
            d = pd.DataFrame(rows).assign(tag=tag, prio=i)
            parts.append(d)
    if not parts:
        return pd.DataFrame(columns=["start", "end", "days", "val", "form", "accn", "tag"])
    d = pd.concat(parts)
    d["start"], d["end"] = pd.to_datetime(d.start), pd.to_datetime(d.end)
    d["days"] = (d.end - d.start).dt.days
    d = d.sort_values(["prio", "filed"], ascending=[True, False]).drop_duplicates(["start", "end"], keep="first")
    return d[["start", "end", "days", "val", "form", "accn", "tag"]].sort_values("end")


def periods(d: pd.DataFrame) -> dict:
    """Fiscal years and the latest TTM for one line. Returns {(kind, end): value}."""
    out = {}
    fy = d[d.days.between(350, 380)]
    for r in fy.itertuples():
        out[("FY", r.end)] = r.val
    if fy.empty:
        return out
    last_fy = fy.end.max()
    ytd = d[(d.end > last_fy) & (d.days.between(80, 290))]
    if not ytd.empty:
        cur = ytd.sort_values(["end", "days"]).iloc[-1]
        prior = d[(abs((d.end - (cur.end - pd.DateOffset(years=1))).dt.days) <= 7) & (abs(d.days - cur.days) <= 7)]
        if not prior.empty:
            out[("TTM", cur.end)] = fy[fy.end == last_fy].val.iloc[0] + cur.val - prior.val.iloc[0]
    return out


def build() -> pd.DataFrame:
    rows = []
    for t, name in COMPS.items():
        f = facts(t)
        vals = {line: periods(durations(f, tags)) for line, tags in LINES.items()}
        keys = sorted(set(vals["revenue"]))
        for k in keys:
            r = {"ticker": t, "company": name, "period": k[0], "end": k[1]}
            for line in LINES:
                r[line] = vals[line].get(k, np.nan)
            rows.append(r)
    df = pd.DataFrame(rows)
    df["capex"] = df.capex_ppe.fillna(0) + df.capex_software.fillna(0)
    df.loc[df.gross_profit.isna(), "gross_profit"] = df.revenue - df.cost_of_revenue
    rev = df.revenue
    df["gross_margin"] = df.gross_profit / rev
    df["rnd_pct"], df["snm_pct"], df["gna_pct"] = df.rnd / rev, df.snm / rev, df.gna / rev
    df["op_margin_gaap"] = df.op_income / rev
    df["sbc_pct"] = df.sbc / rev
    df["op_margin_ex_sbc"] = (df.op_income + df.sbc) / rev
    df["fcf_margin"] = (df.ocf - df.capex) / rev
    df = df.sort_values(["ticker", "end"])
    fy = df[df.period == "FY"].copy()
    fy["revenue_growth"] = fy.groupby("ticker").revenue.pct_change()
    gap = fy.groupby("ticker").end.diff().dt.days
    fy.loc[(gap - 365).abs() > 20, "revenue_growth"] = np.nan
    fy["sales_efficiency"] = fy.groupby("ticker").revenue.diff() / fy.groupby("ticker").snm.shift(1)
    fy.loc[fy.revenue_growth.isna(), "sales_efficiency"] = np.nan
    ttm = df[df.period == "TTM"].copy()
    for i, r in ttm.iterrows():
        p = df[(df.ticker == r.ticker) & (abs((df.end - (r.end - pd.DateOffset(years=1))).dt.days) <= 7)]
        prior_rev = p.revenue.iloc[0] if not p.empty else np.nan
        if p.empty:  # prior TTM is not stored; rebuild from the quarterly revenue file
            q = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
            q = q[q.ticker == r.ticker].sort_values("end")
            e0 = r.end - pd.DateOffset(years=1)
            win = q[(q.end > e0 - pd.DateOffset(months=12)) & (q.end <= e0 + pd.Timedelta(days=7))].tail(4)
            prior_rev = win.revenue.sum() if len(win) == 4 else np.nan
        ttm.loc[i, "revenue_growth"] = r.revenue / prior_rev - 1
    out = pd.concat([fy, ttm]).sort_values(["ticker", "end"])
    return out


def main() -> None:
    S3B.mkdir(parents=True, exist_ok=True)
    df = build()
    df.to_csv(S3B / "peer_costs.csv", index=False)
    cols = ["ticker", "period", "end", "revenue", "revenue_growth", "gross_margin", "rnd_pct", "snm_pct", "gna_pct",
            "op_margin_gaap", "sbc_pct", "op_margin_ex_sbc", "fcf_margin", "sales_efficiency"]
    v = df[cols].copy()
    v["revenue"] = (v.revenue / 1e6).round(0)
    print(v.round(3).to_string())


if __name__ == "__main__":
    main()

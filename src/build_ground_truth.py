"""Build the curated ARR ground-truth tables from the sourced research rows.

Inputs
  research/arr_disclosures_research.csv  every row was seen on its cited page
  data/ground_truth/provided_series.csv  the annual series supplied with the case (confidential; not in the public copy)

Outputs
  data/ground_truth/arr_disclosures.csv  curated, one row per usable disclosure (Kate signs off)
  data/processed/arr_quarterly.csv       total run-rate on Databricks' fiscal quarter grid,
                                         observed points plus prior-year points implied by stated YoY

Curation choices are explicit in CURATION below so they can be reviewed line by line.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "research" / "arr_disclosures_research.csv"
OUT = ROOT / "data" / "ground_truth" / "arr_disclosures.csv"
QOUT = ROOT / "data" / "processed" / "arr_quarterly.csv"

# research row index -> (metric, kind, period_end, period_end_basis, use_in_model, note)
# kind: actual | forecast | benchmark | duplicate
# period_end_basis: stated | fiscal_calendar (quarter label mapped to FY ending Jan 31)
#                   | calendar_quarter (pre-2022 calendar-quarter wording) | intra_quarter (mid-quarter figure)
CURATION = {
    0: ("total_run_rate", "actual", "2019-09-30", "calendar_quarter", True,
        "value from the Oct 2019 release, which states no period; Q3 2019 timing from the Jan 2021 company release "
        "('$200M in Q3 2019'); YoY given only as 'well over 2.5x'"),
    1: ("total_run_rate", "duplicate", "2020-09-30", "calendar_quarter", False, "press duplicate of row 2"),
    2: ("total_run_rate", "actual", "2020-09-30", "calendar_quarter", True, "Q3 2020"),
    3: ("total_run_rate", "actual", "2020-12-31", "calendar_quarter", True, "end of 2020, press only"),
    4: ("total_run_rate", "actual", "2021-08-31", "intra_quarter", True, "milestone timing vague; announce date used, press only"),
    5: ("total_run_rate", "actual", "2021-12-31", "calendar_quarter", True, "end of 2021, press only"),
    6: ("total_run_rate", "actual", "2022-08-05", "intra_quarter", True,
        "spokesperson (TechCrunch, Aug 5 2022): surpassed $1B 'in recent months', no precise timeline; dated at "
        "statement. Fortune (Mar 2023) later says Q2 2022 and >70% growth; the original WSJ report is paywalled. "
        "YoY approximate ('around the 80% mark'); press only"),
    7: ("revenue_fy", "actual", "2023-01-31", "stated", False, "recognised revenue, not run-rate"),
    8: ("warehousing_run_rate", "actual", "2023-04-30", "intra_quarter", False, "Databricks SQL"),
    9: ("total_run_rate", "actual", "2023-07-31", "stated", True, "Series I release"),
    10: ("revenue_fy", "duplicate", "2024-01-31", "stated", False, "press duplicate of row 12"),
    11: ("warehousing_run_rate", "actual", "2024-01-31", "intra_quarter", False, "approximate timing"),
    12: ("revenue_fy", "actual", "2024-01-31", "stated", False, "recognised revenue, not run-rate"),
    13: ("total_run_rate", "forecast", "2024-07-31", "fiscal_calendar", False, "forecast told to investors, not an actual"),
    14: ("warehousing_run_rate", "actual", "2024-06-12", "intra_quarter", False, ""),
    15: ("total_run_rate", "benchmark", "2024-06-30", "intra_quarter", False, "third-party estimate"),
    16: ("total_run_rate", "forecast", "2025-01-31", "stated", False, "'expected to cross $3B' in Q4 FY25; stated 60% YoY refers to Q3 FY25"),
    17: ("warehousing_run_rate", "actual", "2024-12-17", "intra_quarter", False, ""),
    18: ("total_run_rate", "forecast", "2025-07-31", "fiscal_calendar", False, "forecast told to investors, not an actual"),
    19: ("revenue_fy", "actual", "2025-01-31", "stated", False, "recognised revenue, not run-rate"),
    20: ("warehousing_run_rate", "forecast", "2026-01-31", "fiscal_calendar", False, "target"),
    21: ("total_run_rate", "actual", "2025-07-31", "fiscal_calendar", True, "Q2 FY26"),
    22: ("ai_run_rate", "actual", "2025-09-08", "intra_quarter", False, "'Recently exceeding', not stated as Q2; dated at release"),
    23: ("total_run_rate", "actual", "2025-10-31", "fiscal_calendar", True, "Q3 FY26"),
    24: ("ai_run_rate", "actual", "2025-10-31", "fiscal_calendar", False, ""),
    25: ("warehousing_run_rate", "actual", "2025-10-31", "fiscal_calendar", False, ""),
    27: ("total_run_rate", "actual", "2026-01-31", "fiscal_calendar", True, "Q4 FY26"),
    28: ("ai_run_rate", "actual", "2026-01-31", "fiscal_calendar", False, ""),
    29: ("total_run_rate", "actual", "2026-06-16", "intra_quarter", True, "CNBC, Data + AI Summit"),
    30: ("ai_run_rate", "actual", "2026-06-16", "intra_quarter", False, "CNBC only"),
    31: ("total_run_rate", "actual", "2026-07-31", "fiscal_calendar", True, "Q2 FY27"),
    32: ("warehousing_run_rate", "actual", "2026-07-31", "fiscal_calendar", False, "renamed 'Lakehouse'"),
    33: ("lakebase_run_rate", "actual", "2026-07-31", "fiscal_calendar", False, ""),
    34: ("total_run_rate", "benchmark", "2026-07-31", "intra_quarter", False, "third-party estimate"),
}
# row 26 (gross-margin note, no value) is intentionally excluded.

# Field corrections from the Step 2 source audit (research/step2_disclosure_audit.csv), each checked
# against the archived page in data/raw/disclosures/2026-12-05/.
OVERRIDES = {
    # tc_2024_rev.txt: "Databricks generated more than $1.6 billion worth of revenue" (company: "over $1.6 billion")
    10: {"is_floor": True, "quote": "Databricks generated more than $1.6 billion worth of revenue"},
    # tc_2022_1b.txt update note: "growing at around the 80% mark when it reached the $1 billion threshold"
    6: {"quote": "surpassed the 10-figure revenue run rate milestone in recent months but was not able to nail down "
                 "a more precise timeline ... growing at around the 80% mark when it reached the $1 billion threshold"},
    # pr_2024_series_j.txt: the 500+ count is present tense (Dec 2024), not a Q4 FY25 figure; moved to EXTRA below
    16: {"customers_over_1m": None},
}

# Rows the research table does not hold as their own line, taken verbatim from a company release.
EXTRA = [
    {"announce_date": "2024-12-17", "period_end": "2024-12-17", "period_end_basis": "intra_quarter",
     "metric": "customers_over_1m", "kind": "actual", "value_usd_m": None, "is_floor": True, "stated_yoy_pct": None,
     "customers_over_1m": 500.0, "source_type": "company", "confidence": "high", "use_in_model": False,
     "note": "count as of the release (present tense)",
     "source_title": "Databricks is Raising $10B Series J Investment at $62B Valuation",
     "source_url": "https://www.databricks.com/company/newsroom/press-releases/databricks-raising-10b-series-j-investment-62b-valuation",
     "quote": "Having 500+ customers consuming at over $1 million annual revenue run-rate"},
]

COLS = ["announce_date", "period_end", "period_end_basis", "metric", "kind", "value_usd_m", "is_floor",
        "stated_yoy_pct", "customers_over_1m", "source_type", "confidence", "use_in_model", "note",
        "source_title", "source_url", "quote"]


def fiscal_quarter(ts: pd.Timestamp) -> str:
    """Databricks FY ends Jan 31: Feb-Apr = Q1 ... Nov-Jan = Q4; FY named by the calendar year it ends in."""
    fy = ts.year + 1 if ts.month >= 2 else ts.year
    q = {2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 2, 8: 3, 9: 3, 10: 3, 11: 4, 12: 4, 1: 4}[ts.month]
    return f"FY{fy}Q{q}"


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(RAW)
    rows = []
    for i, (metric, kind, pend, basis, use, note) in CURATION.items():
        r = raw.loc[i]
        rows.append({**r.to_dict(), "metric": metric, "kind": kind, "period_end": pend,
                     "period_end_basis": basis, "use_in_model": use, "note": note, **OVERRIDES.get(i, {})})
    d = pd.DataFrame(rows + EXTRA)
    d["is_floor"] = d.is_floor.astype(str).str.lower().eq("true")
    d["period_end"] = pd.to_datetime(d.period_end)
    d = d.sort_values(["metric", "period_end", "announce_date"])[COLS]

    # quarterly total run-rate: observed + implied prior-year (value / (1 + stated YoY))
    obs = d[(d.metric == "total_run_rate") & d.use_in_model].copy()
    obs["point_type"] = "observed"
    imp = obs.dropna(subset=["stated_yoy_pct"]).copy()
    imp["value_usd_m"] = (imp.value_usd_m / (1 + imp.stated_yoy_pct / 100)).round(0)
    imp["period_end"] = imp.period_end - pd.DateOffset(years=1)
    imp["point_type"] = "implied_prior_year"
    imp["note"] = "implied from stated YoY of the later disclosure; floor/floor ratio, error of a few points"
    imp["stated_yoy_pct"] = None
    q = pd.concat([obs, imp])[["period_end", "point_type", "value_usd_m", "is_floor", "stated_yoy_pct",
                                 "period_end_basis", "source_type", "confidence", "announce_date", "note", "source_url"]]
    q["fiscal_quarter"] = q.period_end.map(fiscal_quarter)
    q = q.sort_values(["period_end", "point_type"]).reset_index(drop=True)
    return d, q


if __name__ == "__main__":
    d, q = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    QOUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT, index=False, date_format="%Y-%m-%d")
    q.to_csv(QOUT, index=False, date_format="%Y-%m-%d")
    print(f"wrote {len(d)} rows -> {OUT.relative_to(ROOT)}; {len(q)} rows -> {QOUT.relative_to(ROOT)}")
    print(q[["period_end", "fiscal_quarter", "point_type", "value_usd_m", "stated_yoy_pct", "source_type"]].to_string(index=False))

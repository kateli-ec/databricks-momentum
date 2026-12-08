"""Observation table for the Databricks run-rate reconstruction.

Every row cites the audit row it comes from (research/step2_disclosure_audit.csv, 0-based row index)
and the script asserts that the audited value matches, so nothing enters the model untraced.
Bound types follow the verbatim wording recorded in the audit ("crossed / more than / >" = floor,
bare round numbers and "around" = approx). Forecasts, third-party estimates and the case's chart are
NOT inputs: they are kept for out-of-sample checks (guidance vs reconstruction, reconciliation).

Granularity sets how far above a floor the true value may sit: the largest of 500/100/50/25 ($M)
that divides the stated figure, so "$7B" (granularity $500M) is looser than "$4.8B" ($100M).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "research" / "step2_disclosure_audit.csv"

# (audit_row, model_date, kind, value, note)
# kind: floor | approx (levels, $M); yoy_floor | yoy_approx (%); fy_revenue | fy_revenue_floor ($M);
#       fy_growth_floor (% growth of FY revenue)
ROWS = [
    (5, "2019-09-30", "approx", 200, "Q3 2019 per the Jan 2021 company release; bare round number"),
    (4, "2020-09-30", "floor", 350, "company: '$350M+ revenue run rate as of Q3 2020'"),
    (85, "2020-12-31", "approx", 425, "press: closing 2020 at $425M ARR"),
    (86, "2020-12-31", "yoy_approx", 75, "press: up 75% from year-ago"),
    (87, "2021-08-31", "floor", 600, "press: reached the $600M milestone; dated at announcement"),
    (88, "2021-08-31", "yoy_approx", 75, "press"),
    (89, "2021-12-31", "floor", 800, "press: ended 2021 with more than $800M"),
    (90, "2021-12-31", "yoy_floor", 80, "press: more than an 80% jump"),
    (93, "2022-08-05", "floor", 1000, "press: surpassed $1B 'in recent months'; dated at statement"),
    (94, "2022-07-31", "yoy_approx", 80, "press: 'around the 80% mark' when it reached $1B; timing approximate"),
    (56, "2023-01-31", "fy_revenue", 1000, "press (Bloomberg): $1B revenue FY23"),
    (57, "2023-01-31", "fy_growth_floor", 60, "press: FY23 revenue up more than 60%"),
    (6, "2023-07-31", "floor", 1500, "company: crossed $1.5B run-rate, Q2 FY24"),
    (7, "2023-07-31", "yoy_floor", 50, "company: over 50% YoY"),
    (11, "2024-01-31", "fy_revenue_floor", 1600, "company: over $1.6B revenue FY24"),
    (12, "2024-01-31", "fy_growth_floor", 50, "company: over 50% growth FY24"),
    (15, "2024-10-31", "yoy_floor", 60, "company: >60% YoY in Q3 FY25 (no level given)"),
    (76, "2025-01-31", "fy_revenue", 2600, "press (CNBC): $2.6B revenue FY25"),
    (23, "2025-07-31", "floor", 4000, "company: crossed $4B during Q2 FY26"),
    (24, "2025-07-31", "yoy_floor", 50, "company: >50% YoY"),
    (30, "2025-10-31", "floor", 4800, "company: crossed $4.8B during Q3 FY26"),
    (31, "2025-10-31", "yoy_floor", 55, "company: >55% YoY"),
    (39, "2026-01-31", "floor", 5400, "company: crossed $5.4B during Q4 FY26"),
    (40, "2026-01-31", "yoy_floor", 65, "company: >65% YoY"),
    (105, "2026-06-16", "approx", 6900, "press (CNBC): 'now sits at $6.9 billion'"),
    (106, "2026-06-16", "yoy_floor", 80, "press (CNBC): over 80%"),
    (47, "2026-07-31", "floor", 7000, "company: crossed $7B during Q2 FY27"),
    (48, "2026-07-31", "yoy_floor", 80, "company: >80% YoY"),
]

# Held out from every fit: management forecasts, checked against the reconstruction afterwards.
GUIDANCE = [
    (65, "2024-07-31", 2400, "approx", "told investors (Jun 2024): $2.4B by mid-year"),
    (16, "2025-01-31", 3000, "floor", "company (Dec 2024): expects to cross $3B in Q4 FY25"),
    (73, "2025-07-31", 3700, "approx", "told investors (Jun 2025): $3.7B by July"),
]


def granularity(v: float) -> int:
    for g in (500, 100, 50, 25):
        if v % g == 0:
            return g
    return 25


def headroom_for(value: float, gran: float) -> float:
    return max(0.02, 0.6 * gran / value)


def build(exclude: tuple = ()) -> pd.DataFrame:
    audit = pd.read_csv(AUDIT)
    out = []
    for ref, d, kind, v, note in ROWS:
        assert float(audit.loc[ref, "value"]) == float(v), (ref, audit.loc[ref, "value"], v)
        if ref in exclude:
            continue
        d = pd.Timestamp(d)
        row = {"audit_row": ref, "date": d, "kind": kind, "value": float(v), "sd": np.nan, "headroom": np.nan,
               "fy_start": pd.NaT, "note": note, "source_url": audit.loc[ref, "source_url"],
               "quote": audit.loc[ref, "quote"]}
        g = granularity(v)
        if kind == "floor":
            row["headroom"] = headroom_for(v, g)
        elif kind == "approx":
            row["sd"] = (g / 2) / v / np.sqrt(3) + 0.01  # uniform rounding error + definitional noise
        elif kind == "yoy_floor":
            row["headroom"] = headroom_for(100 + v, 5)
        elif kind == "yoy_approx":
            row["sd"] = 2.5 / (100 + v) / np.sqrt(3) + 0.02
        elif kind in ("fy_revenue", "fy_revenue_floor", "fy_growth_floor"):
            row["fy_start"] = d - pd.DateOffset(years=1) + pd.offsets.MonthEnd(1)
            if kind == "fy_revenue":
                row["sd"] = 50 / v / np.sqrt(3) + 0.01  # rounded to $0.1B
            elif kind == "fy_revenue_floor":
                row["headroom"] = headroom_for(v, 100)
            else:
                row["headroom"] = headroom_for(100 + v, 10)
        out.append(row)
    return pd.DataFrame(out)


if __name__ == "__main__":
    df = build()
    dest = ROOT / "data" / "processed" / "step2" / "reconstruction_inputs.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest, index=False, date_format="%Y-%m-%d", float_format="%.4f")
    print(df[["audit_row", "date", "kind", "value", "sd", "headroom"]].to_string())

"""What drives the rebuilt growth: existing vs new customers, large-customer counts, product lines.

Uses the posterior draws of the main reconstruction (data/processed/step2/databricks_draws.npz) and
only audited disclosures (research/step2_disclosure_audit.csv, cited by row). No figure is invented:
where a decomposition needs an assumption, the assumption is a named parameter and reported.

1. NRR bridge. ARR_t = NRR x ARR_{t-12} + ARR from customers new in the year (gross of churn, which
   NRR already nets). With NRR >= 140% (a floor), new-customer ARR <= ARR_t - 1.40 x ARR_{t-12}, so
   existing customers supplied at least (NRR-1) x ARR_{t-12} of the year's net-new ARR.
2. Large customers. Counts of customers above $1M and $10M run-rate vs the rebuilt total; run-rate
   per $1M+ customer; and a Pareto tail through the two counts, giving the share of revenue in the
   $1M+ and $10M+ tiers under stated caps on the largest customer. Illustrative, flagged as such.
3. Product lines. Sum of disclosed line run-rates vs the rebuilt total at the same date; remainder
   (data engineering, interactive compute, platform) and its implied growth. Assumes no overlap
   between the AI and warehousing figures (not stated by the company).

Usage: uv run python -m src.models.drivers
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed" / "step2"
AUDIT = pd.read_csv(ROOT / "research" / "step2_disclosure_audit.csv")


def load():
    z = np.load(OUT / "databricks_draws.npz")
    grid = pd.to_datetime(z["grid"])
    return grid, z["disclosed"].astype(float)


def at(grid, x, d):
    d = pd.Timestamp(d)
    i = grid.searchsorted(d)
    if grid[i] == d:
        return x[i]
    a, b = grid[i - 1], grid[i]
    w = (d - a).days / (b - a).days
    return np.exp(np.log(x[i - 1]) * (1 - w) + np.log(x[i]) * w)


def q(v, ps=(10, 50, 90)):
    return {f"p{p}": float(np.percentile(v, p)) for p in ps}


def audit(ref, expect):
    v = float(AUDIT.loc[ref, "value"])
    assert v == float(expect), (ref, v, expect)
    return {"audit_row": ref, "quote": AUDIT.loc[ref, "quote"], "source_url": AUDIT.loc[ref, "source_url"]}


def nrr_bridge(grid, x):
    rows = []
    # (audit row, NRR floor %, period end the NRR refers to)
    for ref, nrr, d, label in [(63, 140, "2024-01-31", "FY24 (year to Jan 2024)"),
                               (77, 140, "2025-01-31", "FY25 (year to Jan 2025)"),
                               (43, 140, "2026-01-31", "FY26 (year to Jan 2026)")]:
        src = audit(ref, nrr)
        now, prev = at(grid, x, d), at(grid, x, pd.Timestamp(d) - pd.DateOffset(years=1))
        nn = now - prev
        existing = (nrr / 100 - 1) * prev
        share = existing / nn
        rows.append({"period": label, "period_end": d, "nrr_floor_pct": nrr, **{f"net_new_{k}": v for k, v in q(nn).items()},
                     **{f"existing_min_{k}": v for k, v in q(existing).items()},
                     **{f"existing_share_min_pct_{k}": v * 100 for k, v in q(share).items()},
                     "yoy_pct_p50": float(np.median(now / prev - 1) * 100), **src})
    return rows


def customers(grid, x):
    pts = [(8, "2023-07-31", "over_1m", 300), (19, "2024-12-17", "over_1m", 500), (28, "2025-09-08", "over_1m", 650),
           (37, "2025-12-16", "over_1m", 700), (44, "2026-01-31", "over_1m", 800), (53, "2026-08-13", "over_1m", 1000),
           (78, "2025-04-30", "over_10m", 50), (45, "2026-01-31", "over_10m", 70), (54, "2026-08-13", "over_10m", 100)]
    rows = []
    for ref, d, tier, n in pts:
        src = audit(ref, n)
        rr = at(grid, x, d)
        rows.append({"date": d, "tier": tier, "count_floor": n, "bound": AUDIT.loc[ref, "bound"],
                     "rebuilt_run_rate_p50": float(np.median(rr)),
                     "run_rate_per_customer_m_p50": float(np.median(rr) / n) if tier == "over_1m" else None, **src})
    return rows


def pareto_tail(grid, x, n1=1000, n10=100, d="2026-07-31", caps=(100, 200, 400)):
    """Pareto through N(>$1M)=n1 and N(>$10M)=n10: alpha = log10(n1/n10). Revenue of customers between
    $1M and the cap (largest customer, $M): n1 * E[x | x>1M, x<cap] with a truncated Pareto.
    The counts are floors, so alpha is approximate. Illustrative only."""
    a = np.log10(n1 / n10)
    total = at(grid, x, d)
    out = []
    for cap in caps:
        def rev(lo):
            nlo = n1 * lo ** (-a)
            if abs(a - 1) < 1e-6:
                return nlo * lo * np.log(cap / lo)
            return nlo * lo * a / (a - 1) * (1 - (cap / lo) ** (1 - a))
        r1, r10 = rev(1.0), rev(10.0)
        out.append({"alpha": a, "largest_customer_cap_m": cap, "rev_over_1m_m": r1, "rev_over_10m_m": r10,
                    "share_over_1m_pct_p50": float(np.median(r1 / total) * 100),
                    "share_over_10m_pct_p50": float(np.median(r10 / total) * 100)})
    return out


def product_lines(grid, x):
    # Jul 2026: warehousing ("Lakehouse") >= $1.5B growing >100% YoY; Lakebase >= $100M; AI $1.7B (Jun 16, CNBC)
    sql = audit(50, 1500); lb = audit(52, 100); ai = audit(107, 1700); sqlg = audit(51, 100)
    ai_prev = audit(25, 1000)  # "recently crossed" $1B, Sep 8 2025
    tot_now = at(grid, x, "2026-07-31")
    tot_prev = at(grid, x, "2025-07-31")
    parts_now = 1500 + 100 + 1700
    rem_now = tot_now - parts_now
    # year-ago parts: warehousing <= 1500/2 (growth >100%); AI ~ $1.0B (crossed shortly before Sep 2025);
    # Lakebase ~0 (Neon acquired May 2025; Lakebase launched Jun 2025)
    parts_prev = 750 + 1000 + 0
    rem_prev = tot_prev - parts_prev
    return {
        "date": "2026-07-31",
        "total_p50": float(np.median(tot_now)), "total_prev_p50": float(np.median(tot_prev)),
        "lines": [
            {"line": "Data warehousing (Lakehouse / SQL)", "now": 1500, "now_bound": "floor", "year_ago": 750, "year_ago_basis": "<= half of now (growth >100%)", **sql},
            {"line": "AI products", "now": 1700, "now_bound": "approx (Jun 16, 2026)", "year_ago": 1000, "year_ago_basis": "crossed $1B shortly before Sep 8, 2025", **ai},
            {"line": "Lakebase", "now": 100, "now_bound": "floor", "year_ago": 0, "year_ago_basis": "launched Jun 2025", **lb},
        ],
        "remainder": {**{f"now_{k}": v for k, v in q(rem_now).items()}, **{f"year_ago_{k}": v for k, v in q(rem_prev).items()},
                      **{f"growth_pct_{k}": v for k, v in q((rem_now / rem_prev - 1) * 100).items()},
                      **{f"share_of_net_new_pct_{k}": v for k, v in q((rem_now - rem_prev) / (tot_now - tot_prev) * 100).items()}},
        "named_lines_share_of_net_new_pct_p50": float(np.median((parts_now - parts_prev) / (tot_now - tot_prev)) * 100),
        "assumptions": ["AI and warehousing run-rates do not overlap (not stated by the company)",
                        "warehousing a year earlier at most half its Jul 2026 level (stated >100% growth)",
                        "AI a year earlier ~$1.0B (crossed $1B shortly before Sep 8, 2025)"],
        "sources": [sqlg],
    }


if __name__ == "__main__":
    grid, x = load()
    res = {"nrr_bridge": nrr_bridge(grid, x), "customers": customers(grid, x),
           "pareto_tail": pareto_tail(grid, x), "product_lines": product_lines(grid, x)}
    (OUT / "drivers.json").write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps({k: v for k, v in res.items() if k != "customers"}, indent=1, default=float)[:4000])

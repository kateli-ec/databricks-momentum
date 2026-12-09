"""Step 6 of the revised plan: monitoring design (no scheduler; Kate, 2026-12-06).

One table of what to watch after the presentation: each monitor's reading, as-of date, thresholds (set here,
before the next readings exist), which case it informs and when the next reading arrives. Every reading is
computed from data in the repository; refreshing is one command (README, step 10).

Output: data/processed/step5/monitors.csv

Usage: uv run python -m src.models.monitors
"""
import json

import numpy as np
import pandas as pd

from src.models import direction_contest as C
from src.models import forecast as F

S5 = F.S5
ROOT = F.PROCESSED.parents[1]


def main() -> None:
    rows = []
    sp = pd.read_csv(S5 / "signposts.csv")
    fc = pd.read_csv(S5 / "forecast.csv").set_index("fiscal_quarter")
    b1 = pd.read_csv(S5 / "forecast_b1.csv").set_index("fiscal_quarter")
    q = pd.read_csv(F.PROCESSED / "step2" / "databricks_quarterly.csv")
    hist = q[q.period_end <= "2026-07-31"]
    record = hist.net_new_p50.max()
    avg4 = hist.net_new_p50.tail(4).mean()
    gt = pd.read_csv(ROOT / "data" / "ground_truth" / "arr_disclosures.csv")
    last = gt[(gt.metric == "total_run_rate") & (gt.kind == "actual") & (gt.source_type == "company")].sort_values("announce_date").iloc[-1]
    grid = pd.read_csv(S5 / "scorecard_grid.csv")
    hi = grid[grid.verdict.str.startswith("Favours the base")].headline_usd_m.min()
    miss = grid[grid.verdict.str.startswith("Miss")].headline_usd_m.max()
    wh = pd.read_csv(S5 / "scorecard_wording_history.csv")

    rows.append({"id": "disclosure", "monitor": "Databricks' Q3 FY27 release (quarter to Oct 31 2026)", "kind": "Company disclosure",
                 "as_of": last.announce_date, "reading": f"Not yet disclosed; last release >${last.value_usd_m / 1000:.0f}B, >{last.stated_yoy_pct:.0f}% for {last.period_end}",
                 "bull_if": f"Headline >${hi / 1000:.1f}B or more, or growth >85% (scorecard)", "bear_if": f"Headline >${miss / 1000:.1f}B or lower, or growth >55% or lower",
                 "lean": "Pending", "informs": "Base (C2) vs downside vs growth holds; refit the rebuild",
                 "next_reading": f"Past releases came {wh.days_after_quarter_end.min()}–{wh.days_after_quarter_end.max()} days after quarter-end"})
    rows.append({"id": "net_new", "monitor": "Net-new run-rate added in the quarter", "kind": "Company disclosure (derived)",
                 "as_of": "2026-07-31", "reading": f"Record ${record / 1000:.2f}B (Q2 FY27); trailing-year average ${avg4 / 1000:.2f}B",
                 "bull_if": f"${b1.loc['Q3 FY27', 'net_new_p50'] / 1000:.2f}B or more (growth holds)", "bear_if": f"Below ${avg4 / 1000:.2f}B (fade)",
                 "lean": "Pending", "informs": f"Base needs about ${fc.loc['Q3 FY27', 'net_new_p50'] / 1000:.2f}B", "next_reading": "With the Q3 FY27 release"})

    d = C.panel()
    w = d.pivot_table(index="cq", columns="ticker", values="yoy")
    s = w["SNOW"].dropna()
    ch = [100 * (s.iloc[-1] - s.iloc[-2]), 100 * (s.iloc[-2] - s.iloc[-3])]
    snow_end = d[d.ticker == "SNOW"].dropna(subset=["revenue"]).end.max()
    rows.append({"id": "snowflake", "monitor": "Snowflake's YoY growth change (reports before Databricks for the same quarter)", "kind": "Peer filing (SEC)",
                 "as_of": str(pd.Timestamp(snow_end).date()),
                 "reading": f"{100 * (np.exp(s.iloc[-2]) - 1):.0f}% → {100 * (np.exp(s.iloc[-1]) - 1):.0f}% ({ch[0]:+.1f} log points)",
                 "bull_if": "Accelerates", "bear_if": "Decelerates two quarters running",
                 "lean": "Bull" if ch[0] > 0 else ("Bear" if ch[0] < 0 and ch[1] < 0 else "Neutral"),
                 "informs": "Upside or downside to C2 for the same quarter (Databricks-specific pattern, r = 0.55; not an input)",
                 "next_reading": "Snowflake's report for the quarter to Jan 31 2027"})
    pk = pd.read_csv(F.PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    peer = F.peer_growth_at(sorted({pd.Timestamp(x) for x in ("2026-04-30", "2026-07-31", "2026-10-31")}))
    rows.append({"id": "peers", "monitor": "Peer revenue growth (Snowflake, MongoDB, Datadog, Elastic; input to M1 and C2)", "kind": "Peer filings (SEC)",
                 "as_of": str(pk[pk.ticker.isin(["SNOW", "MDB", "DDOG", "ESTC"])].end.max().date()),
                 "reading": " → ".join(f"{100 * (np.exp(v) - 1):.0f}%" for v in peer.values),
                 "bull_if": "Rising", "bear_if": "Falling two quarters running",
                 "lean": "Bull" if peer.iloc[-1] > peer.iloc[-2] else ("Bear" if peer.iloc[-1] < peer.iloc[-2] < peer.iloc[-3] else "Neutral"),
                 "informs": "Downside case and C2's peer component", "next_reading": "Peers' reports for the quarter to Jan 2027"})
    cf = pd.read_csv(F.PROCESSED / "step3b" / "customer_features.csv", parse_dates=["quarter_end"])
    x = cf[(cf.entity == "DBX") & (cf.family == "cust_sec") & (cf.variant == "share_peers_active")].dropna(subset=["yoy_log"]).sort_values("quarter_end")
    aug = pd.read_csv(F.PROCESSED / "step4" / "signal_augmented.csv").set_index("id")
    rows.append({"id": "sec_relationships", "monitor": "Companies naming a relationship with Databricks in SEC filings (share of all relationships named; the one predictive signal)",
                 "kind": "Alternative data (SEC EDGAR)", "as_of": str(x.quarter_end.iloc[-1].date()),
                 "reading": f"{100 * x.value.iloc[-1]:.0f}% of all relationships named, YoY {100 * x.yoy_log.iloc[-1]:+.0f} log points; implies {aug.loc['cust_sec-h1', 'adj_last_pp']:+.1f} pts to C2 (not applied)",
                 "bull_if": "Share rising year over year", "bear_if": "Share falling year over year two quarters running",
                 "lean": "Bull" if x.yoy_log.iloc[-1] > 0 else ("Bear" if (x.yoy_log.tail(2) < 0).all() else "Neutral"),
                 "informs": "Two quarters ahead (Q4 FY27 onwards)", "next_reading": "Quarterly, from new 10-K/10-Q filings"})
    ser = pd.DataFrame(json.loads((ROOT / "site/step4_data/sig_series.json").read_text())["rows"])
    asof = ser.quarter_end.max()
    for r in sp.itertuples():
        rows.append({"id": r.id, "monitor": r.signpost, "kind": "Alternative data" if r.id != "nrr" else "Company disclosure",
                     "as_of": asof if r.id != "nrr" else "2026-01-31", "reading": r.reading, "bull_if": r.bull_if, "bear_if": r.bear_if,
                     "lean": r.lean, "informs": "Scenario narrative" + (" (PyPI series broken in Aug 2026; read with care)" if r.break_affected else ""),
                     "next_reading": "Monthly downloads; quarterly reading" if r.id != "nrr" else "Next fundraising or annual release"})
    rows.append({"id": "azure_standard", "monitor": "Azure retires the Standard tier (forced upgrade to Premium: interactive compute +37.5% per DBU)",
                 "kind": "Pricing event", "as_of": "2026-11-12", "reading": "In effect from Oct 1 2026, phased (Microsoft docs; research/pricing_notes.md)",
                 "bull_if": "Upgrades go through (adds price to volume)", "bear_if": "Customers move workloads to cheaper Jobs compute instead",
                 "lean": "Bull (modest, unsized)", "informs": "Q3 and Q4 FY27; list prices otherwise flat since 2020", "next_reading": "Not measurable from free data; watch commentary"})
    desk = ser[(ser.signal == "desktop") & (ser.entity == "DBX")].sort_values("quarter_end")
    hn = ser[(ser.signal == "hnjobs") & (ser.entity == "DBX")].sort_values("quarter_end")
    rows.append({"id": "free_edition", "monitor": "Free Edition funnel: Databricks desktop installs share (Windows and macOS)", "kind": "Alternative data, forward only",
                 "as_of": asof, "reading": f"{desk.value.iloc[-1]:.1f}% ({desk.fiscal_quarter.iloc[-1]}), from {desk.value.iloc[-5]:.1f}% a year earlier",
                 "bull_if": "Rising while paid signals also rise", "bear_if": "Rising alone (free use not converting)", "lean": "Monitor only",
                 "informs": "Acquisition; contaminated by Free Edition since June 2025", "next_reading": "Monthly"})
    rows.append({"id": "demand_hiring", "monitor": "Demand-side hiring: share of HN job posts naming Databricks among peers", "kind": "Alternative data, forward only",
                 "as_of": asof, "reading": f"{hn.value.iloc[-1]:.1f}% ({hn.fiscal_quarter.iloc[-1]}), from {hn.value.iloc[-5]:.1f}% a year earlier",
                 "bull_if": "Rising year over year", "bear_if": "Falling year over year two quarters running", "lean": "Monitor only",
                 "informs": "Expansion; not predictive in tests (Step 3)", "next_reading": "Monthly (HN 'Who is hiring')"})
    m = pd.DataFrame(rows)
    m.to_csv(S5 / "monitors.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 90)
    print(m[["id", "as_of", "reading", "lean"]].to_string())


if __name__ == "__main__":
    main()

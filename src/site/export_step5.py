"""Export the Step 5 forecast and its review for the analyst dashboard (tab 4).

Datasets (site/step4_data/fc_*.json; dollar fields in whole dollars, the dashboard's convention):
  fc_vars     variables: target, inputs, and what was excluded or unavailable
  fc_models   every model considered, built or not, with its result or the reason it was not built
  fc_diag     error, bias and 80%-interval coverage per model and horizon, comps and Databricks
  fc_path     each model's backtest forecast against the rebuilt Databricks path
  fc_netnew   net-new ARR: rebuilt history and what each forecast implies
  fc_fan      run-rate history and forecast quantiles (base) with the downside median
  fc_scen     scenario table
  fc_sign     signposts
  fc_checks   what a sceptical reviewer would ask, with the evidence and what remains open

Usage: uv run python -m src.site.export_step5
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED
from src.models import forecast as F
from src.site import export_step4 as e4

S5 = PROCESSED / "step5"
M = 1e6


def r1(v):
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), 1)


def main():
    e4.CODE["export5"] = e4.ROOT / "src/site/export_step5.py"
    e4.CODE["forecast"] = e4.ROOT / "src/models/forecast.py"
    e4.CODE["contest"] = e4.ROOT / "src/models/direction_contest.py"
    e4.CODE["combos"] = e4.ROOT / "src/models/combination_check.py"
    e4.CODE["diag"] = e4.ROOT / "src/models/forecast_diagnostics.py"
    s = json.loads((S5 / "summary.json").read_text())
    dg = json.loads((S5 / "diagnostics.json").read_text())
    q = pd.read_csv(PROCESSED / "step2" / "databricks_quarterly.csv")
    j = s["jump_off"]
    last = q[q.period_end == "2026-07-31"].iloc[0]
    # reference class: fastest YoY growth any comp reached at a run-rate (quarterly revenue x 4) of $4B or more
    cp = F.comps_panel().dropna(subset=["rev_yoy_log"])
    cp = cp[cp.revenue * 4 >= 4e9]
    top = cp.loc[cp.rev_yoy_log.idxmax()]
    ref = f"no comp has grown faster than {100 * np.expm1(top.rev_yoy_log):.0f}% above a $4B run-rate ({top.entity}, {top.quarter_end:%b %Y})"
    x4, d4 = s["forecast_final"]["Q2 FY28"], s["forecast_registered"]["Q2 FY28"]
    coef = pd.read_csv(S5 / "coefficients.csv")
    tranco = len(pd.read_csv(PROCESSED / "step4" / "tranco_tests.csv"))
    tests = sum(r["tests"] for r in json.loads((e4.OUT / "sig_tests.json").read_text())["rows"] if r["used_to_choose"]) + tranco

    cst = pd.read_csv(PROCESSED / "refclass" / "contest_scores.csv").set_index("id")
    rc_cases, rc_dates = int(cst.loc["refclass-h1-C2", "cases"]), int(cst.loc["refclass-h1-C2", "dates"])
    V = [
        ("Target", "Databricks run-rate, rebuilt", "Annualised revenue run-rate (month x 12), rebuilt from 28 audited disclosures as 4,000 plausible paths (tab 2). Last anchored by a disclosure at Jul 31 2026.",
         "Company and press disclosures; data/processed/step2/databricks_draws.npz", f"${j['rr_p50'] / 1000:.2f}B at Jul 31 2026 (median), up {j['yoy_pct_p50']:.0f}%", "All models: what is forecast, and the jump-off"),
        ("Input", "Last YoY growth", "Databricks' YoY growth at the jump-off, per path.", "Rebuild", f"{j['yoy_pct_p50']:.1f}% (median)", "B1 growth holds; one of the six models in the base case (C2)"),
        ("Input", "Last quarter's net-new ARR", "Run-rate added in the quarter to Jul 31 2026, per path.", "Rebuild", f"${last.net_new_p50 / 1000:.2f}B (80% range ${last.net_new_p10 / 1000:.2f}-{last.net_new_p90 / 1000:.2f}B)", "B2 hold net-new"),
        ("Input", "Last quarter's sequential growth", "QoQ growth of the run-rate in the quarter to Jul 31 2026.", "Rebuild", f"{last.qoq_pct_p50:.0f}% (median)", "B3 hold sequential growth"),
        ("Input", "Peer revenue growth", "Mean YoY revenue growth of Snowflake, MongoDB, Datadog and Elastic (fixed set). All four have reported the quarter nearest Oct 31 2026.",
         "SEC filings; data/processed/comps_revenue_quarterly.csv", f"{j['peer_yoy_pct_jul26']:.1f}% (Jul 2026); {j['peer_yoy_pct_oct26']:.1f}% (Oct 2026, reported)", "M1 momentum + peers"),
        ("Input", "Databricks' lead over peers", "Databricks' YoY log growth minus the peers' mean.", "Rebuild and SEC filings", f"{j['rel_pts_p50']:.0f} log points (median)", "M1"),
        ("Input", "Reference class: 36 fast-growing software companies", "Every SEC filer in software (SIC 7370-7379) that grew 30% or more at a $1B+ run-rate in some quarter, tagged as business software from name and industry only; quarterly revenue from XBRL.",
         "SEC EDGAR frames and company facts; data/processed/refclass/", f"{rc_cases} one-quarter cases on {rc_dates} dates", "Fits M1 and FADE inside C2; decides the model contest; sets the net-new base rates"),
        ("Input", "How fast a lead fades on comps", "Pooled regression of each comp's lead over its peers at t+h on its lead at t (no company intercepts). Also supplies the out-of-sample errors that set the forecast ranges.",
         "Five comps, exact revenue (SEC filings)", "; ".join(f"after {int(r.h)}q keeps {r.b:.0%}" for r in coef.itertuples()), "M1 coefficients; ranges for every model"),
        ("Excluded (tested)", "Alternative-data signals", "Package downloads, GitHub, Hacker News, SEC filings, customer stories, Wikipedia, Google Trends, Tranco web rank and company groups.",
         "Tabs 3c-3h", f"{tests} tests used to choose; three passed only with the opposite sign to their causal story", "None: kept as monitors and signposts (decision a)"),
        ("Not available", "Bookings, RPO, quarterly NRR, customer counts by quarter, guidance", "What a public company reports and Databricks, as a private company, does not.", "-", "NRR only as a floor (>140%) once or twice a year", "-"),
        ("Not available", "Cloud-spend and card panels", "Customers' actual spend on Databricks.", "Paid vendors (tab 3h)", "Excluded by the free-data rule", "-"),
    ]
    vars_ = [{"id": f"v{i}", "role": a, "variable": b, "definition": c, "source": d, "latest": e, "used_in": f} for i, (a, b, c, d, e, f) in enumerate(V)]

    cst = pd.read_csv(PROCESSED / "refclass" / "contest_scores.csv").set_index("id")
    cdm = pd.read_csv(PROCESSED / "refclass" / "contest_dm.csv").set_index("id")
    cs = lambda smp, h, m: float(cst.loc[f"{smp}-h{h}-{m}", "mae_pp"])
    cd = lambda smp, h, vs="B1": float(cdm.loc[f"{smp}-h{h}-C2-vs-{vs}", "p"])
    fp = lambda p: "< 0.001" if p < 0.001 else (f"{p:.4f}" if p < 0.01 else f"{p:.2f}")
    rc_cases, rc_dates = int(cst.loc["refclass-h1-C2", "cases"]), int(cst.loc["refclass-h1-C2", "dates"])
    dm = pd.DataFrame(dg["models"]).set_index("id")
    g = lambda k, c: dm.loc[k, c]
    Mx = [
        ("C2", "C2 · Median of six simple models (base case)", "Each quarter, the median of B1, B2, B3, NN, M1 and FADE (M1 and FADE fitted on the reference class)", "Built · final base case (contest, 2026-12-06)",
         f"Reference class error {cs('refclass', 1, 'C2'):.1f} / {cs('refclass', 2, 'C2'):.1f} pts against {cs('refclass', 1, 'B1'):.1f} / {cs('refclass', 2, 'B1'):.1f} for B1 (Diebold-Mariano p = {fp(cd('refclass', 1))} / {fp(cd('refclass', 2))}); "
         f"Databricks {cs('databricks', 1, 'C2'):.1f} / {cs('databricks', 2, 'C2'):.1f} pts, level with B1",
         "The only model that beat growth holds clearly on 36 companies, and it is level with it on Databricks. A median needs no fitted weights."),
        ("B1", "B1 · Hold YoY growth (growth holds)", "Growth at t+h = growth at t", "Built · was the base case; now the 'growth holds' upside reference",
         f"Five-comp backtest: comps {g('B1-h1', 'comps_mae_pp'):.1f} / {g('B1-h2', 'comps_mae_pp'):.1f} pts, Databricks {g('B1-h1', 'dbx_mae_pp'):.1f} / {g('B1-h2', 'dbx_mae_pp'):.1f} pts, unbiased. "
         f"Contest (more Databricks forecast dates): reference class {cs('refclass', 1, 'B1'):.1f} / {cs('refclass', 2, 'B1'):.1f} pts, Databricks {cs('databricks', 1, 'B1'):.1f} / {cs('databricks', 2, 'B1'):.1f} pts",
         "Best on Databricks' own history at two quarters, close to best at one; no assumption about how a lead fades."),
        ("NN", "NN · Hold net-new, YoY form", "Net-new over the year ahead = net-new over the year just ended", "Built · in C2 (contest)",
         f"Reference class {cs('refclass', 1, 'NN'):.1f} / {cs('refclass', 2, 'NN'):.1f} pts; Databricks {cs('databricks', 1, 'NN'):.1f} / {cs('databricks', 2, 'NN'):.1f} pts",
         "Worst alone on the reference class, but it pulls the median toward 'dollars added stay the same'."),
        ("FADE", "FADE · Growth fades at the reference-class pace", "YoY growth at t+h = a + b x growth at t, pooled over the reference class", "Built · in C2 (contest)",
         f"Reference class {cs('refclass', 1, 'FADE'):.1f} / {cs('refclass', 2, 'FADE'):.1f} pts; Databricks {cs('databricks', 1, 'FADE'):.1f} / {cs('databricks', 2, 'FADE'):.1f} pts",
         "A simple growth-decay model: how fast growth itself fades, not the lead over peers."),
        ("M1", "M1 · Momentum + peers", "Growth = peer growth + lead; lead at t+h = a + b x lead at t, pooled over comps", "Built · registered selection; shown as the downside",
         f"Best on comps ({g('M1-h1', 'comps_mae_pp'):.1f} / {g('M1-h2', 'comps_mae_pp'):.1f} pts) but too low on Databricks at {int(g('M1-h1', 'dbx_too_low'))} of {int(g('M1-h1', 'dbx_origins'))} origins",
         f"Its key assumption, that Databricks' lead fades at the comps' pace, has not held. Fitted on the reference class it is still too low on Databricks ({cs('databricks', 1, 'M1'):.1f} pts)."),
        ("B2", "B2 · Hold net-new ARR", "Net-new per quarter at t+h = net-new at t", "Built · baseline",
         f"Comps {g('B2-h1', 'comps_mae_pp'):.1f} / {g('B2-h2', 'comps_mae_pp'):.1f} pts; Databricks {g('B2-h1', 'dbx_mae_pp'):.1f} / {g('B2-h2', 'dbx_mae_pp'):.1f} pts",
         "The primary momentum measure. Its October answer is close to the downside case."),
        ("B3", "B3 · Hold sequential growth", "QoQ growth at t+h = QoQ growth at t", "Built · baseline",
         f"Comps {g('B3-h1', 'comps_mae_pp'):.1f} / {g('B3-h2', 'comps_mae_pp'):.1f} pts; Databricks {g('B3-h1', 'dbx_mae_pp'):.1f} / {g('B3-h2', 'dbx_mae_pp'):.1f} pts",
         "Closest to the trend-only reconstruction; flattered on Databricks because the rebuild is smooth between disclosures."),
        ("T0", "Trend-only reconstruction (tab 2)", "State-space trend of the rebuilt path, extrapolated", "Built separately · pre-registered nowcast",
         "Oct 2026 median $8.53B (80% range $8.08-8.99B), registered 2026-12-05", "Not backtested here: it needs disclosure-style inputs that comps do not have. Graded against the next disclosure."),
        ("AVG", "Average of B1 and M1", "Equal-weight mean of the two forecasts", "Diagnostic only (not registered)",
         f"Best on comps ({g('AVG-h1', 'comps_mae_pp'):.1f} / {g('AVG-h2', 'comps_mae_pp'):.1f} pts); on Databricks {g('AVG-h1', 'dbx_mae_pp'):.1f} / {g('AVG-h2', 'dbx_mae_pp'):.1f} pts, still too low",
         "Superseded by the registered contest (C1 = average of B1, M1 and FADE; C2 = median of all six), which tested combinations on 36 companies."),
        ("SIG", "Signal-augmented regressions", "Baseline + one alternative-data signal", "Built and tested in Steps 3-4c",
         f"{tests} tests; none helps with its expected sign", "Decision (a): signals are monitors, not inputs."),
        ("AR", "Databricks-only time series (AR, ARIMA)", "Fit Databricks' own growth dynamics", "Not built",
         "-", "About 20 overlapping quarters of estimated data: it would fit the rebuild's smoothing, not Databricks."),
        ("HB", "Hierarchical growth-decay model", "Each company's lead fades at its own speed, pulled toward the group's", "Not built (next model; FADE is the pooled version)",
         "-", "The principled middle between M1 (all companies alike) and B1 (no fade). The best use of more time."),
        ("ML", "Machine learning (boosted trees, neural nets)", "Flexible fit on comps' history", "Not built",
         "-", "About 100 comp cases: far too few; it would overfit."),
        ("REF", "Reference class: growth at scale", "What comps' growth did after reaching Databricks' size", "Used as a sanity check, not a model",
         ref[0].upper() + ref[1:], "Databricks has no precedent at its scale; the year-ahead extrapolation must say so."),
        ("SIZE", "Growth that slows with size (decay or S-curve)", "Growth falls as the run-rate gets bigger", "Covered in part by FADE",
         "-", "FADE fits how growth fades on the 36-company reference class; an explicit size term was not added (the reference class has few cases above $4B)."),
        ("BU", "Bottom-up: customers x spend per customer", "Forecast customer count and average spend separately", "Not possible",
         "-", "Databricks does not publish customer counts or spend per customer each quarter."),
        ("GUID", "Peer guidance as an input", "Snowflake and others guide next-quarter revenue", "Not built",
         "-", "Would sharpen peer growth for the January forecast; not registered, and secondary to the lead question."),
    ]
    models = [{"id": a, "model": b, "rule": c, "status": d, "result": e, "why": f} for a, b, c, d, e, f in Mx]

    diag = [{k: (r1(v) if isinstance(v, float) else v) for k, v in r.items()} | {"id": k} for k, r in dm.reset_index().set_index("id", drop=False).to_dict(orient="index").items()]
    path = pd.read_csv(S5 / "diag_dbx_path.csv").to_dict(orient="records")
    nn = pd.read_csv(S5 / "diag_netnew.csv")
    for c in ("net_new_p50", "net_new_p10", "net_new_p90"):
        nn[c] = nn[c] * M
    fc = pd.read_csv(S5 / "forecast.csv")
    reg = pd.read_csv(S5 / "forecast_registered.csv")
    b1f = pd.read_csv(S5 / "forecast_b1.csv")
    fan = [{"id": r.fiscal_quarter, "fiscal_quarter": r.fiscal_quarter, "period_end": r.period_end, "kind": "history",
            "rr_p10": r.rr_p10 * M, "rr_p50": r.rr_p50 * M, "rr_p90": r.rr_p90 * M, "yoy_pct_p50": r.yoy_pct_p50, "disclosed_near": bool(r.level_disclosed_near)}
           for r in q[(q.period_end >= "2023-01-31") & (q.period_end <= "2026-07-31")].itertuples()]
    for r, d, b in zip(fc.itertuples(), reg.itertuples(), b1f.itertuples()):
        fan.append({"id": r.fiscal_quarter, "fiscal_quarter": r.fiscal_quarter, "period_end": r.quarter_end, "kind": r.status,
                    "rr_p10": r.rr_p10 * M, "rr_p25": r.rr_p25 * M, "rr_p50": r.rr_p50 * M, "rr_p75": r.rr_p75 * M, "rr_p90": r.rr_p90 * M,
                    "yoy_pct_p50": r.yoy_pct_p50, "downside_rr_p50": d.rr_p50 * M, "downside_yoy_pct_p50": d.yoy_pct_p50,
                    "holds_rr_p50": b.rr_p50 * M, "holds_yoy_pct_p50": b.yoy_pct_p50})
    sc = pd.read_csv(S5 / "scenarios.csv")
    hold = b1f.assign(id=b1f.fiscal_quarter + "-Growth holds", scenario="Growth holds", percentile=50, run_rate=b1f.rr_p50, yoy_pct=b1f.yoy_pct_p50,
                      net_new=b1f.net_new_p50, description="")[[c for c in sc.columns]]
    sc = pd.concat([sc, hold]).reset_index(drop=True)
    sc["o"] = sc.fiscal_quarter.map({"Q3 FY27": 0, "Q4 FY27": 1, "Q2 FY28": 2}) * 10 + sc.scenario.map({"Bear": 1, "Lead fades like peers": 2, "Base": 3, "Growth holds": 4, "Bull": 5})
    sc = sc.sort_values("o").drop(columns="o")
    sc["run_rate"] *= M
    sc["net_new"] *= M
    PLAIN = {"Bear": "Low edge of the base case's 80% range, not a separate case: net-new well below the recent pace for two quarters, as in a sharp cut in customer spending. Each column is its own percentile across the 4,000 histories, so the row is not one path",
             "Base": "Median of six forecasting models (C2): growth cools slightly, net-new just above the record",
             "Bull": "High edge of the base case's 80% range, not a separate case: net-new well above the record. Each column is its own percentile, so the row is not one path",
             "Growth holds": "YoY growth stays at its July rate (B1, the former base case): needs a record quarter about 25% above the last",
             "Lead fades like peers": "Databricks' lead over its peers shrinks at the pace the comps' leads did (the rule written in advance)"}
    sc["description"] = sc.scenario.map(PLAIN).fillna(sc.description)
    # the 10th and 90th percentiles are the edges of the base case's range, not cases with a story of their own (review, 2026-12-08)
    sc["scenario"] = sc.scenario.replace({"Bear": "Range: 10th percentile", "Bull": "Range: 90th percentile"})
    sign = pd.read_csv(S5 / "signposts.csv").to_dict(orient="records")

    be = dg["base_effect"]
    sg = dg["m1_vs_b1_comps"]
    nn_prev = float(q[q.period_end == "2025-07-31"].net_new_p50.iloc[0])
    snow = F.comps_panel().dropna(subset=["rev_yoy_log"]).query("entity == 'SNOW'").sort_values("quarter_end").iloc[-1]
    peer_top = f"{100 * np.expm1(snow.rev_yoy_log):.0f}% (quarter to {snow.quarter_end:%b %Y})"

    # figures quoted in the tab's plain-language explainers, all computed here
    cases = pd.read_csv(S5 / "backtest_cases.csv", parse_dates=["origin"])
    cp_all = F.comps_panel().dropna(subset=["rev_yoy_log", "peer_rev_yoy_log", "rel_rev_yoy_log"])
    facts = {
        "corr_own_peer": (float(np.corrcoef(cp_all.rev_yoy_log, cp_all.peer_rev_yoy_log)[0, 1]), "Correlation of a comp's YoY growth with its peers' mean growth"),
        "corr_lead_peer": (float(np.corrcoef(cp_all.rel_rev_yoy_log, cp_all.peer_rev_yoy_log)[0, 1]), "Correlation of a comp's lead over peers with the peers' mean growth"),
        "panel_rows": (len(cp_all), "Comp-quarters with own growth, peer growth and lead"),
        "n_comps": (cases.entity.nunique(), "Comps in the backtest"),
        "first_origin": (f"{cases.origin.min():%b %Y}", "First backtest origin"),
        "last_origin": (f"{cases.origin.max():%b %Y}", "Last backtest origin"),
        "cases_h1": (int(dm.loc["B1-h1", "comps_cases"]), "One-quarter forecasts per model on comps"),
        "cases_h2": (int(dm.loc["B1-h2", "comps_cases"]), "Two-quarter forecasts per model on comps"),
        "dates_h1": (sg["1"]["dates"], "Distinct forecast dates, one quarter ahead"),
        "dates_h2": (sg["2"]["dates"], "Distinct forecast dates, two quarters ahead"),
        "dbx_h1": (int(dm.loc["B1-h1", "dbx_origins"]), "Databricks backtest origins, one quarter ahead"),
        "dbx_h2": (int(dm.loc["B1-h2", "dbx_origins"]), "Databricks backtest origins, two quarters ahead"),
        "gain_h1": (sg["1"]["mean_gain_pp"], "M1 error advantage over B1 on comps, one quarter (pts)"),
        "gain_h2": (sg["2"]["mean_gain_pp"], "M1 error advantage over B1 on comps, two quarters (pts)"),
        "t_h1": (sg["1"]["t_by_date"], "t statistic of that advantage, by date, one quarter"),
        "t_h2": (sg["2"]["t_by_date"], "t statistic of that advantage, by date, two quarters"),
    }
    for r in coef.itertuples():
        facts[f"keep_h{int(r.h)}"] = (100 * r.b, f"Share of a lead kept after {int(r.h)} quarter(s), pooled comps fit")
        facts[f"pairs_h{int(r.h)}"] = (int(r.pairs), f"Comp observations in the {int(r.h)}-quarter fit")
    fact_rows = [{"id": k, "value": (round(v, 2) if isinstance(v, float) else v), "label": lab} for k, (v, lab) in facts.items()]

    # one real backtest case, used as the worked example in 4d
    EX_E, EX_O = "SNOW", pd.Timestamp("2024-01-31")
    ex = cases[(cases.entity == EX_E) & (cases.origin == EX_O) & (cases.model.isin(["B1", "M1", "B2", "B3"])) & (cases.h.isin(F.HORIZONS))]
    ex_rows = [{"id": f"{r.model}-h{r.h}", "model": r.model, "name": F.NAMES[r.model], "h": int(r.h),
                "origin": f"{EX_O:%b %Y}", "target": f"{F.shift(EX_O, int(r.h)):%b %Y}",
                "forecast_pct": round(100 * np.expm1(r.forecast), 1), "actual_pct": round(100 * np.expm1(r.actual), 1),
                "miss_pp": round(100 * (np.expm1(r.actual) - np.expm1(r.forecast)), 1)} for r in ex.itertuples()]
    ex_rows.sort(key=lambda r: (["B1", "M1", "B2", "B3"].index(r["model"]), r["h"]))
    sh = json.loads((PROCESSED / "refclass" / "contest_decision.json").read_text())["scenario_shares"]
    C = [
        ("Holding growth needs a record quarter", "Resolved (was high)",
         f"To keep growing about 81% in the October quarter, Databricks must add about ${b1f.net_new_p50.iloc[0] / 1000:.2f}B of new run-rate, about 25% above the record "
         f"(${be['net_new_q2_fy27_p50'] / 1000:.2f}B). A year ago the October quarter was unusually strong (${be['net_new_q3_fy26_p50'] / 1000:.2f}B, against ${nn_prev / 1000:.2f}B the quarter before), so the bar for YoY growth is high. "
         f"Across the reference class, after a record quarter, the next was at least 1.25x the record about {100 * sh['a: at least 1.25x the record']:.0f}% of the time.",
         f"This was the main reason to re-open the base case. The base (C2) needs ${be['base_case_net_new_q3_fy27_p50'] / 1000:.2f}B, just above the record; the downside ${be['downside_net_new_q3_fy27_p50'] / 1000:.2f}B.",
         f"In the reference class, the quarter after a record stayed at or above the trailing-year average in {100 - 100 * sh['c: below the trailing-year average']:.0f}% of cases; Databricks has done so more often. The October release settles it."),
        ("The ranges were too narrow", "Medium",
         f"An 80% range should contain the real outcome 8 times out of 10. In the backtest, the base case's range did so only {g('B1-h1', 'comps_cov80_pct'):.0f}% / {g('B1-h2', 'comps_cov80_pct'):.0f}% of the time on comps "
         f"and {g('B1-h1', 'dbx_cov80_pct'):.0f}% / {g('B1-h2', 'dbx_cov80_pct'):.0f}% on Databricks (one / two quarters ahead).",
         f"Widened with one stretch factor per model and horizon, set on the comps and written down before running (x{g('B1-h1', 'k'):.2f} and x{g('B1-h2', 'k'):.2f}); the base case C2 uses the same errors and stretch, centred on C2. "
         f"Coverage is now {g('B1-h1', 'comps_cov80_cal_pct'):.0f}% / {g('B1-h2', 'comps_cov80_cal_pct'):.0f}% on comps and {g('B1-h1', 'dbx_cov80_cal_pct'):.0f}% / {g('B1-h2', 'dbx_cov80_cal_pct'):.0f}% on Databricks.",
         f"The downside's ranges were not widened (they already held 80% on comps) and held only {g('M1-h1', 'dbx_cov80_cal_pct'):.0f}% / {g('M1-h2', 'dbx_cov80_cal_pct'):.0f}% on Databricks: its problem is a lean, not width."),
        ("The comps winner may have won by luck", "Medium",
         f"Momentum + peers beat hold growth on comps by only {sg['1']['mean_gain_pp']:.1f} / {sg['2']['mean_gain_pp']:.1f} points. A t statistic of {sg['1']['t_by_date']:.1f} / {sg['2']['t_by_date']:.1f} "
         f"(across {sg['1']['dates']} / {sg['2']['dates']} dates) is well below the usual bar of about 2, so the gap could be chance.",
         f"Superseded: on the 36-company reference class, C2 beats hold growth with p = {fp(cd('refclass', 1))} / {fp(cd('refclass', 2))} and momentum + peers with p = {fp(cd('refclass', 1, 'M1'))} / {fp(cd('refclass', 2, 'M1'))}.", "-"),
        ("We changed the model after seeing results", "Medium",
         "The first rule picked momentum + peers; we then switched to hold growth after seeing Databricks' results. That second choice was post hoc.",
         f"We re-ran the choice as a registered contest on {rc_cases} cases from 36 companies, with the rule and the Diebold-Mariano test written down first (research/phase0_tests.md). C2 won it; the rule, not us, picked it.",
         "The contest's reference class was screened after the first results were known, but by fixed SEC criteria. Both earlier answers are still published: growth holds (B1) and the downside (M1)."),
        ("Databricks' 'actuals' are our own rebuild", "Medium",
         "Databricks does not report quarterly numbers, so its backtest 'actuals' are our rebuild. The rebuild is smooth between disclosures, which makes smooth-extrapolating models look better than they are.",
         "The model was chosen on comps, which report exact revenue. Databricks is only the check.",
         "Only Databricks' next disclosures can test this. The October nowcasts were written down in advance."),
        ("Neighbouring forecasts are not independent", "Medium",
         "YoY growth for one quarter shares three of its four quarters with the next one, so back-to-back errors move together. We have fewer truly independent tests than the case count suggests.",
         "Significance tests average all cases on the same date first.", "Treat any gap between models under about 1 point as noise."),
        ("No company has grown this fast at this size", "Medium",
         f"Holding growth to Jul 2027 means a run-rate of about ${b1f.rr_p50.iloc[-1] / 1000:.1f}B; the base case gives ${x4['rr_p50'] / 1000:.1f}B (+{x4['yoy_pct_p50']:.0f}%). By comparison, {ref}.",
         f"Jul 2027 is labelled an extrapolation and shown as a span from the downside (${d4['rr_p50'] / 1000:.1f}B, +{d4['yoy_pct_p50']:.0f}%) to growth holds.",
         "FADE, in the base case, fits how growth fades on the reference class; there are few reference cases above $4B."),
        ("How 'run-rate' is defined", "Low",
         "One 2022 report suggests Databricks computes run-rate as quarterly revenue x 4. The rebuild uses monthly revenue x 12, which comes out higher when a company is growing.",
         "Noted in research as an open lead.", "Could shift the dollar level by a few percent; growth rates are much less affected."),
        ("Which peers we compare against", "Low",
         f"Four peers (Confluent stopped filing in 2026). Snowflake is the closest match and its growth recently picked up to {peer_top}.",
         "The peer set was fixed in advance, the same as in Steps 3-4.", "-"),
    ]
    checks = [{"id": f"c{i}", "issue": a, "severity": b, "evidence": c, "what_we_did": d, "open": e} for i, (a, b, c, d, e) in enumerate(C)]

    w = e4.write
    src5 = ["data/processed/step5/ (forecast.py, forecast_diagnostics.py)"]
    w("fc_vars", vars_, ["export5", "forecast"], src5)
    w("fc_models", models, ["export5", "forecast", "diag"], src5)
    w("fc_diag", diag, ["export5", "diag"], ["data/processed/step5/diag_models.csv"])
    w("fc_path", [dict(r, id=r["id"]) for r in path], ["export5", "diag"], ["data/processed/step5/diag_dbx_path.csv"])
    w("fc_netnew", nn.to_dict(orient="records"), ["export5", "diag"], ["data/processed/step5/diag_netnew.csv; step2/databricks_quarterly.csv"])
    w("fc_fan", fan, ["export5", "forecast"], ["data/processed/step2/databricks_quarterly.csv; step5/forecast.csv, forecast_registered.csv"])
    w("fc_scen", sc.to_dict(orient="records"), ["export5", "forecast"], ["data/processed/step5/scenarios.csv"])
    w("fc_sign", sign, ["export5", "forecast"], ["data/processed/step5/signposts.csv"])
    w("fc_checks", checks, ["export5", "diag"], ["data/processed/step5/diagnostics.json"])
    w("fc_facts", fact_rows, ["export5", "forecast", "diag"], ["data/processed/features_quarterly_comps (comps panel); step5/coefficients.csv, backtest_cases.csv, diagnostics.json"])
    ORDER = ["C2", "B1", "B2", "B3", "NN", "M1", "FADE"]
    con = []
    for m in ORDER:
        r = {"id": m, "model": m}
        for smp, tag in (("refclass", "rc"), ("databricks", "dbx")):
            for h in (1, 2):
                r[f"{tag}_mae_h{h}"] = round(cs(smp, h, m), 2)
                r[f"{tag}_bias_h{h}"] = round(float(cst.loc[f"{smp}-h{h}-{m}", "bias_pp"]), 2)
        con.append(r)
    con.append({"id": "p_vs_B1", "model": "C2 vs B1, p", **{f"rc_mae_h{h}": round(cd("refclass", h), 4) for h in (1, 2)},
                **{f"dbx_mae_h{h}": round(cd("databricks", h), 4) for h in (1, 2)}})
    w("fc_contest", con, ["export5", "contest"], ["data/processed/refclass/contest_scores.csv, contest_dm.csv"])
    w("fc_example", ex_rows, ["export5", "forecast"], ["data/processed/step5/backtest_cases.csv"])
    combos = pd.read_csv(PROCESSED / "refclass" / "combination_check.csv").to_dict(orient="records")
    w("fc_combos", combos, ["export5", "combos"], ["data/processed/refclass/combination_check.csv (from refclass/cases.csv)"])


if __name__ == "__main__":
    main()

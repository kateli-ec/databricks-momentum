"""Phase 0.4: post-disclosure scorecard, written before Databricks discloses Q3 FY27 (quarter to Oct 31 2026).

1. Wording history: how Databricks' own fiscal-quarter releases rounded the run-rate and growth they
   announced ("Surpasses $XB", "Grows >Y% YoY"), against the rebuilt values for the same quarters.
2. Scenario to wording: the headline each Q3 FY27 and Q4 FY27 scenario would most likely produce, using
   those rounding habits (run-rate floored to $0.1B, or to a round $0.5B; growth floored to 5 points).
3. Scorecard grid: for every plausible Q3 FY27 headline from $7.0B to $9.5B, the range of true run-rates it
   implies, its position in the base, downside and pre-registered nowcast ranges, the minimum net-new ARR it
   implies, and the verdict rule below. Same for every growth floor from 55% to 95%.

Verdict rule (fixed here, before the disclosure):
- A headline ">$H" means the true run-rate lies in [H, H x (1 + g)], with g the largest gap between a
  headline and the rebuilt median in the wording history.
- Evidence ratio = P(that range | base) / P(that range | downside), from each case's widened forecast range.
  Above 3: favours the base (growth holds). Below 1/3: favours the downside (lead fades like peers).
  Otherwise: does not separate them.
- The same rule applies to the growth floor, as a cross-check.
- If the whole range sits below the base's 10th percentile: a miss; revisit the base case. If H is above
  the base's 90th percentile: a beat; revisit the upside.

CDFs are interpolated linearly between the saved percentiles (10, 25, 50, 75, 90) and use split-normal
tails beyond them. Growth is reported as a cross-check, not combined with the run-rate (they are not
independent).

Outputs (data/processed/step5/): scorecard_wording_history.csv, scorecard_scenarios.csv,
scorecard_grid.csv, scorecard_growth_grid.csv.

Usage: uv run python -m src.models.scorecard
"""
import json
import math

import numpy as np
import pandas as pd
from scipy import stats

from src.models import forecast as F

S5 = F.S5
S2 = F.PROCESSED / "step2"
GT = F.PROCESSED.parent / "ground_truth" / "arr_disclosures.csv"
Z90 = stats.norm.ppf(0.9)


def cdf_from_q(q: dict):
    """q: {percentile: value}. Linear between knots, split-normal tails."""
    ps = sorted(q)
    xs = np.array([q[p] for p in ps])
    us = np.array(ps) / 100
    lo_sd = (q[50] - q[10]) / Z90
    hi_sd = (q[90] - q[50]) / Z90

    def f(x):
        if x <= xs[0]:
            return float(stats.norm.cdf((x - q[50]) / lo_sd) * us[0] / stats.norm.cdf((xs[0] - q[50]) / lo_sd))
        if x >= xs[-1]:
            tail = 1 - stats.norm.cdf((xs[-1] - q[50]) / hi_sd)
            return float(1 - (1 - stats.norm.cdf((x - q[50]) / hi_sd)) * (1 - us[-1]) / tail)
        return float(np.interp(x, xs, us))
    return f


def floor_to(v, step):
    return math.floor(v / step + 1e-9) * step


def wording_history() -> pd.DataFrame:
    d = pd.read_csv(GT)
    d = d[(d.metric == "total_run_rate") & (d.kind == "actual") & (d.source_type == "company") & (d.period_end_basis.isin(["fiscal_calendar", "stated"]))
          & (d.is_floor.astype(str) == "True") & d.stated_yoy_pct.notna()]
    q = pd.read_csv(S2 / "databricks_quarterly.csv").set_index("period_end")
    rows = []
    for r in d.itertuples():
        if r.period_end not in q.index:
            continue
        x = q.loc[r.period_end]
        rows.append({"id": r.period_end, "period_end": r.period_end, "fiscal_quarter": x.fiscal_quarter, "announce_date": r.announce_date,
                     "days_after_quarter_end": (pd.Timestamp(r.announce_date) - pd.Timestamp(r.period_end)).days,
                     "headline_usd_m": r.value_usd_m, "rebuilt_rr_p50": x.rr_p50, "headline_gap_pct": 100 * (x.rr_p50 / r.value_usd_m - 1),
                     "headline_step_usd_m": 1000 if r.value_usd_m % 1000 == 0 else (500 if r.value_usd_m % 500 == 0 else 100),
                     "growth_floor_pct": r.stated_yoy_pct, "rebuilt_yoy_p50": x.yoy_pct_p50, "growth_gap_pp": x.yoy_pct_p50 - r.stated_yoy_pct})
    return pd.DataFrame(rows).sort_values("period_end")


def main() -> None:
    hist = wording_history()
    hist.to_csv(S5 / "scorecard_wording_history.csv", index=False, float_format="%.2f")
    g_rr = max(0.0, hist.headline_gap_pct.max()) / 100
    g_yoy = max(0.0, hist.growth_gap_pp.max())
    print(hist.round(2).to_string())
    print(f"headline headroom g = {100 * g_rr:.1f}%, growth headroom = {g_yoy:.1f} pp")

    fc = pd.read_csv(S5 / "forecast.csv").set_index("fiscal_quarter")          # base: C2 since the direction contest
    b1 = pd.read_csv(S5 / "forecast_b1.csv").set_index("fiscal_quarter")
    reg = pd.read_csv(S5 / "forecast_registered.csv").set_index("fiscal_quarter")
    nc = json.loads((S2 / "nowcast_preregistered.json").read_text())
    jul = pd.read_csv(S2 / "databricks_quarterly.csv").set_index("period_end").loc["2026-07-31"]
    record_nn = pd.read_csv(S2 / "databricks_quarterly.csv").net_new_p50.max()
    P = (10, 25, 50, 75, 90)
    qrr = lambda t, fq: {p: t.loc[fq, f"rr_p{p}"] for p in P}
    qyy = lambda t, fq: {p: t.loc[fq, f"yoy_pct_p{p}"] for p in P}

    # 2. scenario -> likely wording
    sc = []
    for fq in ("Q3 FY27", "Q4 FY27"):
        cases = [("Bear (base, 10th pct)", fc.loc[fq, "rr_p10"], fc.loc[fq, "yoy_pct_p10"]),
                 ("Base (median of six models, C2)", fc.loc[fq, "rr_p50"], fc.loc[fq, "yoy_pct_p50"]),
                 ("Growth holds (B1, former base)", b1.loc[fq, "rr_p50"], b1.loc[fq, "yoy_pct_p50"]),
                 ("Bull (base, 90th pct)", fc.loc[fq, "rr_p90"], fc.loc[fq, "yoy_pct_p90"]),
                 ("Downside (lead fades like peers)", reg.loc[fq, "rr_p50"], reg.loc[fq, "yoy_pct_p50"])]
        if fq in nc:
            cases.append(("Pre-registered nowcast (trend only)", nc[fq]["run_rate"]["p50"], nc[fq]["yoy_pct"]["p50"]))
        for name, rr, yy in cases:
            h1, h5, gf = floor_to(rr, 100), floor_to(rr, 500), floor_to(yy, 5)
            sc.append({"id": f"{fq}-{name.split(' (')[0]}", "fiscal_quarter": fq, "scenario": name, "rr": rr, "yoy_pct": yy,
                       "likely_headline_usd_m": h1, "conservative_headline_usd_m": h5, "likely_growth_floor_pct": gf,
                       "wording": f"Grows >{gf:.0f}% YoY, surpasses ${h1 / 1000:.1f}B revenue run-rate (or ${h5 / 1000:.1f}B if rounded to a half billion)"})
    sc = pd.DataFrame(sc)
    sc.to_csv(S5 / "scorecard_scenarios.csv", index=False, float_format="%.2f")
    print(sc[["fiscal_quarter", "scenario", "wording"]].to_string())

    # 3. grid for Q3 FY27
    fq = "Q3 FY27"
    Fb, Fd = cdf_from_q(qrr(fc, fq)), cdf_from_q(qrr(reg, fq))
    Fn = cdf_from_q({p: nc[fq]["run_rate"][f"p{p}"] for p in P})
    Fh = cdf_from_q(qrr(b1, fq))
    rows = []
    for H in np.arange(7000, 9501, 100):
        U = H * (1 + g_rr)
        pb, pd_ = Fb(U) - Fb(H), Fd(U) - Fd(H)
        ratio = pb / pd_ if pd_ > 0 else np.inf
        if U < fc.loc[fq, "rr_p10"]:
            verdict = "Miss: below the base's 10th percentile; revisit the base case"
        elif H > fc.loc[fq, "rr_p90"]:
            verdict = "Beat: above the base's 90th percentile; revisit the upside"
        elif ratio > 3:
            verdict = "Favours the base (C2)"
        elif ratio < 1 / 3:
            verdict = "Favours the downside (lead fades like peers)"
        else:
            verdict = "Does not separate base and downside"
        nn_min = H - jul.rr_p50
        rows.append({"id": f"{H:.0f}", "headline_usd_m": H, "true_range_hi_usd_m": U,
                     "base_pct_rank": 100 * Fb(H), "downside_pct_rank": 100 * Fd(H), "nowcast_pct_rank": 100 * Fn(H), "growth_holds_pct_rank": 100 * Fh(H),
                     "evidence_ratio_holds_vs_base": (Fh(U) - Fh(H)) / pb if pb > 0 else np.inf,
                     "p_range_base": pb, "p_range_downside": pd_, "evidence_ratio": ratio,
                     "nowcast_inside_80": bool(nc[fq]["run_rate"]["p10"] <= H <= nc[fq]["run_rate"]["p90"] or nc[fq]["run_rate"]["p10"] <= U <= nc[fq]["run_rate"]["p90"]),
                     "net_new_min_usd_m": nn_min, "net_new_min_vs_record_pct": 100 * (nn_min / record_nn - 1),
                     "can_meet_base_net_new": bool(U - jul.rr_p50 >= fc.loc[fq, "net_new_p50"]), "verdict": verdict})
    grid = pd.DataFrame(rows)
    grid.to_csv(S5 / "scorecard_grid.csv", index=False, float_format="%.4f")
    print(grid.round(2).to_string())

    Gb, Gd = cdf_from_q(qyy(fc, fq)), cdf_from_q(qyy(reg, fq))
    gr = []
    for G in range(55, 100, 5):
        U = G + g_yoy
        pb, pd_ = Gb(U) - Gb(G), Gd(U) - Gd(G)
        ratio = pb / pd_ if pd_ > 0 else np.inf
        gr.append({"id": str(G), "growth_floor_pct": G, "true_range_hi_pct": U, "base_pct_rank": 100 * Gb(G), "downside_pct_rank": 100 * Gd(G),
                   "evidence_ratio": ratio,
                   "verdict": "Miss: below the base's 10th percentile" if U < fc.loc[fq, "yoy_pct_p10"] else
                   ("Beat: above the base's 90th percentile" if G > fc.loc[fq, "yoy_pct_p90"] else
                    ("Favours the base" if ratio > 3 else ("Favours the downside" if ratio < 1 / 3 else "Does not separate")))})
    gr = pd.DataFrame(gr)
    gr.to_csv(S5 / "scorecard_growth_grid.csv", index=False, float_format="%.4f")
    print(gr.round(2).to_string())


if __name__ == "__main__":
    main()

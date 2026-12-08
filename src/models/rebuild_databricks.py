"""Rebuild Databricks' quarterly run-rate path, with uncertainty, and run every check on it.

Steps (each writes to data/processed/step2/):
  definition  Which run-rate definition fits recognised revenue? Fit without any FY revenue rows under
              "quarter" (quarter x 4) and "month" (month x 12); predict FY23-FY25 revenue.
  main        The reconstruction: all inputs, chosen definition. Quarterly table + monthly path.
  holdout     Refit without FY25 revenue ($2.6B) and predict it.
  guidance    Management forecasts (never fitted) vs the reconstruction.
  timing      Leave-one-out: drop each 2023+ level disclosure (and its paired YoY) and ask where the
              disclosed figure falls in the predictive distribution from everything else.
  sensitivity Headroom x0.5 / x2, irregular noise 1% / 4%.
  reconcile   The case's annual chart vs the reconstruction at calendar year-ends.
  nowcast     Trend-only forecast for Q3 FY27 (Oct 31, 2026) and Q4 FY27 (Jan 31, 2027). Written once,
              before the Q3 FY27 disclosure, and committed (pre-registration).

Usage: uv run python -m src.models.rebuild_databricks [step ...]   (default: all)
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import arviz as az
import numpy as np
import pandas as pd

from src.models import inputs_databricks as inp
from src.models import reconstruct as rc

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed" / "step2"
GRID = rc.month_grid("2019-01-31", "2027-01-31")
FQE = [d for d in GRID if d.month in (1, 4, 7, 10)]  # fiscal quarter-ends
FY_ROWS = ("fy_revenue", "fy_revenue_floor", "fy_growth_floor")
FY_ACTUAL = {"FY23": ("2023-01-31", 1000, "exact"), "FY24": ("2024-01-31", 1600, "floor"), "FY25": ("2025-01-31", 2600, "exact")}


def fiscal_label(d: pd.Timestamp) -> str:
    fy = d.year + (1 if d.month > 1 else 0)
    q = {4: 1, 7: 2, 10: 3, 1: 4}[d.month]
    return f"Q{q} FY{str(fy)[2:]}"


def fit(obs, definition="quarter", seed=7, **kw):
    m = rc.build_model(obs, GRID, definition=definition, start_level_usd_m=150, **kw)
    idata = rc.fit(m, seed=seed)
    diag = {"rhat_max": float(az.summary(idata, var_names=["sigma_g", "g0", "l0", "eps"])["r_hat"].max()),
            "divergences": int(idata.sample_stats.diverging.sum())}
    return idata, diag


def at_dates(x: np.ndarray, dates) -> np.ndarray:
    """x: T x S draws on GRID (levels, not logs); returns len(dates) x S, log-linear interpolation."""
    lx = np.log(x)
    out = []
    for d in dates:
        fi = rc.frac_index(GRID, pd.Timestamp(d))
        lo = int(np.floor(fi)); hi = min(lo + 1, len(GRID) - 1); w = fi - lo
        out.append(np.exp(lx[lo] * (1 - w) + lx[hi] * w))
    return np.array(out)


def fy_revenue_draws(idata, fy_end: str) -> np.ndarray:
    ma = rc.draws(idata, "month_avg")
    e = GRID.searchsorted(pd.Timestamp(fy_end))
    return ma[e - 11:e + 1].sum(axis=0) / 12


def q(x, p=(10, 50, 90)):
    return {f"p{k}": float(np.percentile(x, k)) for k in p}


def step_definition(base):
    res = {}
    obs = base[~base.kind.isin(FY_ROWS)]
    for definition in ("quarter", "month"):
        idata, diag = fit(obs, definition)
        r = {"diagnostics": diag}
        errs = []
        for k, (fe, actual, bound) in FY_ACTUAL.items():
            d = fy_revenue_draws(idata, fe)
            r[k] = {**q(d), "reported": actual, "bound": bound, "error_pct_p50": float((np.median(d) / actual - 1) * 100)}
            errs.append(np.log(np.median(d) / actual))
        r["rmse_log_pct"] = float(np.sqrt(np.mean(np.square(errs))) * 100)
        res[definition] = r
    return res


def quarterly_table(idata, obs) -> pd.DataFrame:
    dis = rc.draws(idata, "disclosed")
    tr = rc.draws(idata, "trend")
    lv = at_dates(dis, FQE)
    lt = at_dates(tr, FQE)
    rows = []
    disclosed_q = set(pd.to_datetime(obs[obs.kind.isin(["floor", "approx"])].date).dt.to_period("M"))
    for i, d in enumerate(FQE):
        r = {"period_end": d.date(), "fiscal_quarter": fiscal_label(d)}
        r.update({f"rr_{k}": v for k, v in q(lv[i]).items()})
        r.update({f"trend_{k}": v for k, v in q(lt[i]).items()})
        if i >= 1:
            r.update({f"net_new_{k}": v for k, v in q(lv[i] - lv[i - 1]).items()})
            r.update({f"trend_net_new_{k}": v for k, v in q(lt[i] - lt[i - 1]).items()})
            r.update({f"qoq_pct_{k}": v for k, v in q((lv[i] / lv[i - 1] - 1) * 100).items()})
        if i >= 4:
            r.update({f"yoy_pct_{k}": v for k, v in q((lv[i] / lv[i - 4] - 1) * 100).items()})
            r.update({f"net_new_ttm_{k}": v for k, v in q(lv[i] - lv[i - 4]).items()})
        near = [p for p in disclosed_q if abs((p.to_timestamp(how="end") - d).days) <= 45]
        r["level_disclosed_near"] = bool(near)
        rows.append(r)
    return pd.DataFrame(rows)


def step_main(base, definition):
    idata, diag = fit(base, definition)
    tab = quarterly_table(idata, base)
    mon = rc.summarise(idata, GRID, "disclosed")
    mon = mon.merge(rc.summarise(idata, GRID, "trend").rename(columns=lambda c: c if c == "date" else "trend_" + c), on="date")
    tab.to_csv(OUT / "databricks_quarterly.csv", index=False, float_format="%.2f")
    mon.to_csv(OUT / "databricks_monthly.csv", index=False, date_format="%Y-%m-%d", float_format="%.2f")
    np.savez_compressed(OUT / "databricks_draws.npz", disclosed=rc.draws(idata, "disclosed").astype("float32"),
                        trend=rc.draws(idata, "trend").astype("float32"),
                        month_avg=rc.draws(idata, "month_avg").astype("float32"),
                        grid=np.array([d.strftime("%Y-%m-%d") for d in GRID]))
    # fit check: each input vs the posterior
    fitchk = []
    dis = rc.draws(idata, "disclosed")
    for r in base.itertuples():
        if r.kind in ("floor", "approx"):
            x = at_dates(dis, [r.date])[0]
            fitchk.append({"audit_row": r.audit_row, "date": str(r.date.date()), "kind": r.kind, "value": r.value,
                           **q(x), "p_below_value": float((x < r.value).mean())})
        elif r.kind in ("yoy_floor", "yoy_approx"):
            x = (at_dates(dis, [r.date])[0] / at_dates(dis, [r.date - pd.DateOffset(years=1)])[0] - 1) * 100
            fitchk.append({"audit_row": r.audit_row, "date": str(r.date.date()), "kind": r.kind, "value": r.value,
                           **q(x), "p_below_value": float((x < r.value).mean())})
        elif r.kind in ("fy_revenue", "fy_revenue_floor"):
            x = fy_revenue_draws(idata, str(r.date.date()))
            fitchk.append({"audit_row": r.audit_row, "date": str(r.date.date()), "kind": r.kind, "value": r.value,
                           **q(x), "p_below_value": float((x < r.value).mean())})
    pd.DataFrame(fitchk).to_csv(OUT / "databricks_input_fit.csv", index=False, float_format="%.3f")
    return idata, diag


def step_holdout(base, definition):
    obs = base[~((base.kind == "fy_revenue") & (base.value == 2600))]
    idata, diag = fit(obs, definition)
    d = fy_revenue_draws(idata, "2025-01-31")
    return {"heldout": "FY25 revenue $2.6B", **q(d), "p05": float(np.percentile(d, 5)), "p95": float(np.percentile(d, 95)),
            "reported": 2600, "error_pct_p50": float((np.median(d) / 2600 - 1) * 100), "diagnostics": diag}


def step_guidance(idata):
    dis = rc.draws(idata, "disclosed")
    out = []
    for ref, d, v, bound, note in inp.GUIDANCE:
        x = at_dates(dis, [d])[0]
        out.append({"audit_row": ref, "date": d, "guided": v, "bound": bound, "note": note, **q(x),
                    "p_actual_below_guide": float((x < v).mean())})
    return out


def step_timing(base, definition):
    out = []
    targets = base[(base.kind.isin(["floor", "approx"])) & (base.date >= "2023-01-01")]
    for r in targets.itertuples():
        pair = base[(base.date == r.date) & base.kind.isin(["yoy_floor", "yoy_approx"])].audit_row.tolist()
        obs = base[~base.audit_row.isin([r.audit_row, *pair])]
        idata, diag = fit(obs, definition, seed=11)
        x = at_dates(rc.draws(idata, "disclosed"), [r.date])[0]
        out.append({"audit_row": r.audit_row, "date": str(r.date.date()), "kind": r.kind, "disclosed": r.value,
                    "dropped_also": pair, **q(x), "percentile_of_disclosed": float((x < r.value).mean() * 100),
                    "disclosed_vs_p50_pct": float((r.value / np.median(x) - 1) * 100), "diagnostics": diag})
    return out


def step_sensitivity(base, definition, main_tab):
    res = {}
    for name, kw in {"headroom_x0.5": {"headroom_scale": 0.5}, "headroom_x2": {"headroom_scale": 2.0},
                     "irregular_1pct": {"irregular_sd": 0.01}, "irregular_4pct": {"irregular_sd": 0.04}}.items():
        obs = base.copy()
        if "headroom_scale" in kw:
            obs["headroom"] = obs.headroom * kw.pop("headroom_scale")
        idata, diag = fit(obs, definition, **kw)
        tab = quarterly_table(idata, obs)
        keep = tab[tab.period_end.astype(str) >= "2024-01-31"][["fiscal_quarter", "rr_p50", "net_new_p50", "yoy_pct_p50"]]
        res[name] = {"diagnostics": diag, "quarters": keep.round(1).to_dict(orient="records")}
    return res


def step_reconcile(idata):
    prov = pd.read_csv(ROOT / "data" / "ground_truth" / "provided_series.csv")
    dis = rc.draws(idata, "disclosed")
    out = []
    for r in prov.itertuples():
        d = f"{r.year}-12-31" if str(r.is_year_end) == "True" else "2026-06-30"
        if pd.Timestamp(d) < GRID[0] or pd.Timestamp(d) > GRID[-1]:
            out.append({"year": r.year, "date": d, "provided": r.arr_chained_usd_m, "note": "outside reconstruction window"})
            continue
        x = at_dates(dis, [d])[0]
        out.append({"year": r.year, "date": d, "provided": float(r.arr_chained_usd_m), "provided_label": r.arr_label_usd_m,
                    **q(x), "provided_vs_p50_pct": float((r.arr_chained_usd_m / np.median(x) - 1) * 100),
                    "inside_80pct_band": bool(np.percentile(x, 10) <= r.arr_chained_usd_m <= np.percentile(x, 90))})
    return out


def step_nowcast(idata):
    dis = rc.draws(idata, "disclosed")
    tr = rc.draws(idata, "trend")
    res = {"registered_at_utc": datetime.now(timezone.utc).isoformat(), "method": "trend-only reconstruction; no alt-data signals",
           "note": "Written before Databricks disclosed Q3 FY27. Compare with the next disclosure; do not edit."}
    base = at_dates(dis, ["2026-07-31"])[0]
    for d, lab in (("2026-10-31", "Q3 FY27"), ("2027-01-31", "Q4 FY27")):
        x = at_dates(dis, [d])[0]
        prev = at_dates(dis, [pd.Timestamp(d) - pd.DateOffset(years=1)])[0]
        res[lab] = {"period_end": d, "run_rate": {**q(x, (5, 10, 25, 50, 75, 90, 95))},
                    "yoy_pct": q((x / prev - 1) * 100), "net_new_vs_jul_2026": q(x - base),
                    "p_run_rate_above": {str(k): float((x > k).mean()) for k in (7500, 8000, 8500, 9000)},
                    "p_yoy_above_80": float(((x / prev - 1) > 0.80).mean())}
    return res


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    steps = sys.argv[1:] or ["definition", "main", "holdout", "guidance", "timing", "sensitivity", "reconcile", "nowcast"]
    chk_path = OUT / "databricks_checks.json"
    chk = json.loads(chk_path.read_text()) if chk_path.exists() else {}
    base = inp.build()
    base.to_csv(OUT / "reconstruction_inputs.csv", index=False, date_format="%Y-%m-%d", float_format="%.4f")
    if "definition" in steps:
        chk["definition_test"] = step_definition(base)
        print("definition", json.dumps({k: v["rmse_log_pct"] for k, v in chk["definition_test"].items()}))
    definition = chk.get("definition_choice") or (min(chk["definition_test"], key=lambda k: chk["definition_test"][k]["rmse_log_pct"]) if "definition_test" in chk else "quarter")
    chk["definition_choice"] = definition
    idata = None
    if any(s in steps for s in ("main", "guidance", "reconcile", "nowcast")):
        idata, diag = step_main(base, definition)
        chk["main_diagnostics"] = diag
        print("main", diag)
    if "holdout" in steps:
        chk["holdout_fy25"] = step_holdout(base, definition); print("holdout", chk["holdout_fy25"])
    if "guidance" in steps:
        chk["guidance"] = step_guidance(idata)
    if "timing" in steps:
        chk["timing_loo"] = step_timing(base, definition)
    if "sensitivity" in steps:
        chk["sensitivity"] = step_sensitivity(base, definition, None)
    if "reconcile" in steps and (ROOT / "data" / "ground_truth" / "provided_series.csv").exists():   # not in the public copy
        chk["reconcile_provided"] = step_reconcile(idata)
    if "nowcast" in steps:
        nc_path = OUT / "nowcast_preregistered.json"
        if nc_path.exists():
            print("nowcast already registered; not overwritten")
        else:
            nc_path.write_text(json.dumps(step_nowcast(idata), indent=2))
    chk_path.write_text(json.dumps(chk, indent=2, default=str))
    print("done")

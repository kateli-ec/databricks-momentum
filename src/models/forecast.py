"""Step 5: the forecast, as registered in research/step5_plan.md (commit 8cad7c0, before fitting).

Models, all scored on YoY log growth:
  B1 naive YoY: growth stays at the last observed value.
  B2 naive net-new: net-new per quarter stays at the last quarter's.
  B3 naive sequential: QoQ log growth stays at the last quarter's.
  M1 momentum + peers: relative growth at t+h = a_h + b_h * relative growth at t (pooled over comps,
     no company intercepts); own growth = peer growth + relative growth. Peer growth: actual at h = 1
     (reported by forecast time), held at that value beyond.

Backtest: rolling origin on the five comps (exact revenue), 36 months minimum training, h = 1 and 2;
the same on the rebuilt Databricks quarters per draw as a check. Selection: M1 if its pooled comps
MAE is below each baseline's at both horizons; otherwise the best baseline per horizon.

Forecast from the last anchored quarter (Jul 31 2026) on each of 4,000 draws, plus one comps
out-of-sample residual of the model per draw. The registered selection is written to
forecast_registered.csv; the final base model (FINAL_BASE, a logged deviation) to forecast.csv (h = 1 and 2 drawn jointly from the same
comp-origin). Jul 31 2027 (h = 4) is an extrapolation.

Outputs in data/processed/step5/: backtest_cases.csv, backtest.csv, backtest_dbx.csv,
coefficients.csv, forecast_registered.csv, forecast.csv, scenarios.csv, signposts.csv, summary.json

Usage: uv run python -m src.models.forecast
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, fiscal_quarter
from src.models.screen_features import LAST_TARGET, PEERS_FOR_DBX

S3, S5 = PROCESSED / "step3", PROCESSED / "step5"
MIN_TRAIN_MONTHS = 36
HORIZONS = (1, 2)          # used to select
EXTRA_H = (4,)             # extrapolation only
MODELS = ("B1", "B2", "B3", "M1")
NAMES = {"B1": "Naive YoY", "B2": "Naive net-new", "B3": "Naive sequential growth", "M1": "Momentum + peers"}
ORIGIN = pd.Timestamp("2026-07-31")
SEED = 20261206


def shift(d, q: int):
    return (pd.Timestamp(d) + pd.DateOffset(months=3 * q)) + pd.offsets.MonthEnd(0)


# ---------- comps panel ----------
def comps_panel() -> pd.DataFrame:
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    cols = ["entity", "quarter_end", "revenue", "rev_yoy_log", "rev_qoq_log", "peer_rev_yoy_log", "rel_rev_yoy_log"]
    return c[cols].drop_duplicates(["entity", "quarter_end"]).sort_values(["entity", "quarter_end"]).reset_index(drop=True)


def lookup(p: pd.DataFrame) -> dict:
    return {(r.entity, r.quarter_end): r for r in p.itertuples()}


def fit_m1(pairs: pd.DataFrame, cutoff: pd.Timestamp, h: int) -> tuple[float, float] | None:
    """Pooled OLS of rel(t+h) on rel(t), using only pairs whose target date is on or before cutoff."""
    tr = pairs[(pairs.h == h) & (pairs.target_date <= cutoff)]
    if len(tr) < 12:
        return None
    X = np.c_[np.ones(len(tr)), tr.x.values]
    a, b = np.linalg.lstsq(X, tr.y.values, rcond=None)[0]
    return float(a), float(b)


def m1_pairs(p: pd.DataFrame, horizons) -> pd.DataFrame:
    L = lookup(p)
    out = []
    for r in p.itertuples():
        if pd.isna(r.rel_rev_yoy_log):
            continue
        for h in horizons:
            t = L.get((r.entity, shift(r.quarter_end, h)))
            if t is not None and not pd.isna(t.rel_rev_yoy_log):
                out.append({"entity": r.entity, "origin": r.quarter_end, "target_date": t.quarter_end, "h": h,
                            "x": r.rel_rev_yoy_log, "y": t.rel_rev_yoy_log})
    return pd.DataFrame(out)


def baselines(rev_t, rev_prev, yoy_t, qoq_t, rev_year_ago_target, h):
    """B1-B3 forecasts of YoY log growth at t+h. Works on scalars or arrays."""
    b1 = yoy_t
    b2 = np.log((rev_t + h * (rev_t - rev_prev)) / rev_year_ago_target)
    b3 = np.log(rev_t) + h * qoq_t - np.log(rev_year_ago_target)
    return b1, b2, b3


def comps_backtest(p: pd.DataFrame, horizons) -> pd.DataFrame:
    L = lookup(p)
    pairs = m1_pairs(p, horizons)
    start = p.dropna(subset=["rel_rev_yoy_log"]).quarter_end.min() + pd.DateOffset(months=MIN_TRAIN_MONTHS)
    coef_cache, rows = {}, []
    for r in p.itertuples():
        t = r.quarter_end
        if t < start or pd.isna(r.rel_rev_yoy_log):
            continue
        prev = L.get((r.entity, shift(t, -1)))
        nxt = L.get((r.entity, shift(t, 1)))
        if prev is None or nxt is None or pd.isna(nxt.peer_rev_yoy_log):
            continue
        for h in horizons:
            tgt = L.get((r.entity, shift(t, h)))
            ya = L.get((r.entity, shift(t, h - 4)))
            if tgt is None or ya is None or pd.isna(tgt.rev_yoy_log):
                continue
            key = (t, h)
            if key not in coef_cache:
                coef_cache[key] = fit_m1(pairs, t, h)
            ab = coef_cache[key]
            if ab is None:
                continue
            b1, b2, b3 = baselines(r.revenue, prev.revenue, r.rev_yoy_log, r.rev_qoq_log, ya.revenue, h)
            m1 = nxt.peer_rev_yoy_log + ab[0] + ab[1] * r.rel_rev_yoy_log
            fc = {"B1": b1, "B2": b2, "B3": b3, "M1": m1}
            if any(pd.isna(v) for v in fc.values()):
                continue
            for m, v in fc.items():
                rows.append({"entity": r.entity, "origin": t, "h": h, "model": m, "forecast": v, "actual": tgt.rev_yoy_log,
                             "resid": tgt.rev_yoy_log - v})
    return pd.DataFrame(rows)


# ---------- Databricks ----------
def dbx_inputs():
    d = np.load(PROCESSED / "step2" / "databricks_draws.npz")
    grid = pd.to_datetime(d["grid"])
    rr = pd.DataFrame(d["disclosed"], index=grid)          # monthly run-rate, $M, per draw
    return rr


def peer_growth_at(dates) -> pd.Series:
    """Mean YoY log revenue growth of the fixed peer set at each Databricks quarter end (all 4 within 45 days)."""
    rev = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    rev = rev[rev.ticker.isin(PEERS_FOR_DBX)].sort_values(["ticker", "end"])
    rev["yoy"] = rev.groupby("ticker").revenue.transform(lambda s: np.log(s / s.shift(4)))
    lag = rev.groupby("ticker").end.shift(4)
    rev.loc[((rev.end - lag).dt.days - 365).abs() > 20, "yoy"] = np.nan
    out = {}
    for t in dates:
        near = rev[((rev.end - t).dt.days.abs() <= 45)].dropna(subset=["yoy"])
        if near.ticker.nunique() == len(PEERS_FOR_DBX):
            out[t] = near.groupby("ticker").yoy.first().mean()
    return pd.Series(out)


def dbx_backtest(rr: pd.DataFrame, pairs: pd.DataFrame, peer: pd.Series) -> pd.DataFrame:
    qe = [t for t in rr.index if t.month in (1, 4, 7, 10) and t <= LAST_TARGET]
    rows = []
    for t in qe:
        for h in HORIZONS:
            tt, ya, pv, ty = shift(t, h), shift(t, h - 4), shift(t, -1), shift(t, -4)
            if tt > LAST_TARGET or min(ya, pv, ty) < rr.index.min() or t not in peer.index or shift(t, 1) not in peer.index:
                continue
            ab = fit_m1(pairs, t, h)
            if ab is None:
                continue
            R = lambda d: rr.loc[d].values
            yoy_t = np.log(R(t) / R(ty))
            qoq_t = np.log(R(t) / R(pv))
            actual = np.log(R(tt) / R(ya))
            b1, b2, b3 = baselines(R(t), R(pv), yoy_t, qoq_t, R(ya), h)
            m1 = peer[shift(t, 1)] + ab[0] + ab[1] * (yoy_t - peer[t])
            for m, v in {"B1": b1, "B2": b2, "B3": b3, "M1": m1}.items():
                e = np.abs(actual - v)
                rows.append({"origin": t, "h": h, "model": m, "mae_pp_median_draw": 100 * float(np.median(e))})
    return pd.DataFrame(rows)


# ---------- signposts ----------
def signposts() -> pd.DataFrame:
    ser = pd.DataFrame(json.loads((PROCESSED.parent.parent / "site/step4_data/sig_series.json").read_text())["rows"])
    mix = pd.DataFrame(json.loads((PROCESSED.parent.parent / "site/step4_data/cx_mix.json").read_text())["rows"])
    out = []
    # 1. PyPI client share, YoY
    s = ser[(ser.signal == "pypi") & (ser.entity == "DBX")].sort_values("quarter_end").reset_index(drop=True)
    yoy = [(s.value[i] / s.value[i - 4] - 1) * 100 for i in (len(s) - 2, len(s) - 1)]
    lean = "Bull" if yoy[-1] > 0 else ("Bear" if yoy[-1] < 0 and yoy[-2] < 0 else "Neutral")
    out.append({"id": "pypi_share", "signpost": "Databricks' share of customer tooling downloads versus peers (PyPI client share)",
                "bull_if": "Rising year over year", "bear_if": "Falling year over year for two consecutive quarters",
                "reading": f"{s.fiscal_quarter.iloc[-1]}: {s.value.iloc[-1]:.1f}% vs {s.value.iloc[-5]:.1f}% a year earlier ({yoy[-1]:+.0f}%); {s.fiscal_quarter.iloc[-2]}: {yoy[-2]:+.0f}%",
                "lean": lean, "break_affected": True})
    # 2. AI share of Databricks downloads
    a = mix[mix.line == "AI"].sort_values("quarter_end").reset_index(drop=True)
    ch = [a.share_pct.iloc[-2] - a.share_pct.iloc[-3], a.share_pct.iloc[-1] - a.share_pct.iloc[-2]]
    lean = "Bull" if ch[-1] > 0 else ("Bear" if ch[-1] < 0 and ch[-2] < 0 else "Neutral")
    out.append({"id": "ai_share", "signpost": "AI packages' share of Databricks downloads",
                "bull_if": "Rising quarter on quarter", "bear_if": "Falling for two consecutive quarters",
                "reading": f"{a.fiscal_quarter.iloc[-1]}: {a.share_pct.iloc[-1]:.1f}% (from {a.share_pct.iloc[-2]:.1f}%); {a.fiscal_quarter.iloc[-2]}: from {a.share_pct.iloc[-3]:.1f}%",
                "lean": lean, "break_affected": True})
    # 3. Early-warning rules (same rule as the dashboard's tab 3f, computed for the last two quarters)
    def status(sig, upto):
        x = ser[(ser.signal == sig) & (ser.entity == "DBX")].sort_values("quarter_end")
        x = x[x.quarter_end <= upto].value.values
        if len(x) < 5:
            return None
        v, prev, ya, low4 = x[-1], x[-2], x[-5], x[-5:-1].min()
        return "Warning" if v < low4 else ("Watch" if v < prev or v < ya else "On track")
    qs = sorted(ser[(ser.signal == "desktop") & (ser.entity == "DBX")].quarter_end.unique())[-2:]
    st = {q: {sig: status(sig, q) for sig in ["desktop", "dbt", "sec", "github", "hn"]} for q in qs}
    watch = {q: sum(v in ("Watch", "Warning") for v in st[q].values()) for q in qs}
    lean = "Bull" if watch[qs[-1]] == 0 else ("Bear" if watch[qs[-1]] >= 2 and watch[qs[-2]] >= 2 else "Neutral")
    out.append({"id": "early_warning", "signpost": "Registered early-warning rules (tab 3f: desktop, dbt, SEC, GitHub, HN)",
                "bull_if": "No rule at Watch", "bear_if": "Two or more at Watch for two consecutive quarters",
                "reading": "; ".join(f"{fiscal_quarter(pd.Timestamp(q))}: {watch[q]} at Watch or worse ({', '.join(k for k, v in st[q].items() if v in ('Watch', 'Warning')) or 'none'})" for q in qs),
                "lean": lean, "break_affected": True})
    # 4. Net revenue retention, latest disclosure (research/step2_missing_disclosures.csv)
    nrr = pd.read_csv(PROCESSED.parent.parent / "research/step2_missing_disclosures.csv")
    nrr = nrr[nrr.metric == "net_retention_pct"].dropna(subset=["period_end_inferred"]).sort_values("period_end_inferred")
    last = nrr.iloc[-1]
    v = float(last.value)
    out.append({"id": "nrr", "signpost": "Next disclosed net revenue retention",
                "bull_if": "140% or above", "bear_if": "Below 140%",
                "reading": f"Last disclosed >{v:.0f}% for the year to {pd.Timestamp(last.period_end_inferred):%b %Y}; not repeated in the Aug 2026 release",
                # a reading older than the latest company release is not a current reading: Pending (Kate, 2026-12-08)
                "lean": "Pending" if last.period_end_inferred < "2026-07-31" else ("Bull" if v >= 140 else "Bear"), "break_affected": False})
    return pd.DataFrame(out)


# ---------- main ----------
# Final base model: a logged deviation from the registered selection rule (Kate, 2026-12-06; DECISIONS.md;
# research/step5_results.md section 5). The rule selects M1 on comps, but M1 under-forecast Databricks at
# 20 of 21 origins and a bias-corrected M1 does no better than B1. The registered result is kept and
# shown as the "lead fades like peers" downside case.
FINAL_BASE = "C2"   # direction contest (research/direction_contest.md); B1 kept as forecast_b1.csv


K_GRID = np.round(np.arange(1.00, 3.0001, 0.01), 2)
COVER_TARGET = 0.80
MIN_PAST = 20


def calibrate(cases, model, h):
    """Stretch factor for one model and horizon (rule: research/step5_results.md section 6).
    Past-only 80% intervals on comps, stretched around the median of the past residuals; the smallest
    k on the grid whose coverage is at least 80%."""
    x = cases[(cases.model == model) & (cases.h == h)].sort_values("origin")
    obs = []
    for r in x.itertuples():
        past = x[x.origin <= shift(r.origin, -h)].resid.values
        if len(past) >= MIN_PAST:
            med, lo, hi = np.percentile(past, [50, 10, 90])
            obs.append((r.resid, med, lo, hi))
    o = np.array(obs)
    cov = lambda k: float(np.mean((o[:, 1] + k * (o[:, 2] - o[:, 1]) <= o[:, 0]) & (o[:, 0] <= o[:, 1] + k * (o[:, 3] - o[:, 1]))))
    k = next((k for k in K_GRID if cov(k) >= COVER_TARGET), K_GRID[-1])
    return {"model": model, "h": h, "k": float(k), "cases": len(o), "cov80_before_pct": 100 * cov(1.0), "cov80_after_pct": 100 * cov(k),
            "reached_target": bool(cov(k) >= COVER_TARGET)}


def stretch(r, all_resid, k):
    med = np.median(all_resid)
    return med + k * (r - med)


def fan(chosen, point, cases, rr, t, k=None):
    """Forecast quantiles per horizon: the chosen model's point forecast on each draw plus one comps
    out-of-sample residual of that model (h = 1 and 2 drawn jointly from the same comp-origin).
    With k, each residual is stretched around the median of that model's comps residuals at that horizon."""
    R = lambda d: rr.loc[d].values
    rng = np.random.default_rng(SEED)
    n = rr.shape[1]
    res = cases.pivot_table(index=["entity", "origin"], columns=["model", "h"], values="resid")
    joint = res[[(chosen[1], 1), (chosen[2], 2)]].dropna()
    pick = joint.iloc[rng.integers(0, len(joint), n)].values
    r4 = cases[(cases.model == chosen[4]) & (cases.h == 4)].resid.values
    resid = {1: pick[:, 0], 2: pick[:, 1], 4: r4[rng.integers(0, len(r4), n)]}
    if k is not None:
        for h in resid:
            resid[h] = stretch(resid[h], cases[(cases.model == chosen[h]) & (cases.h == h)].resid.values, k[(chosen[h], h)])
    g = {h: point[h][chosen[h]] + resid[h] for h in HORIZONS + EXTRA_H}
    lvl = {h: R(shift(t, h - 4)) * np.exp(g[h]) for h in g}
    nn = {1: lvl[1] - R(t), 2: lvl[2] - lvl[1], 4: lvl[4] - R(t)}
    rows = []
    for h in HORIZONS + EXTRA_H:
        d = shift(t, h)
        row = {"quarter_end": d.date(), "fiscal_quarter": fiscal_quarter(d), "h": h, "model": chosen[h],
               "status": "extrapolation" if h in EXTRA_H else ("nowcast" if h == 1 else "forecast")}
        for q in (10, 25, 50, 75, 90):
            row[f"rr_p{q}"] = float(np.percentile(lvl[h], q))
            row[f"yoy_pct_p{q}"] = float(np.percentile(100 * (np.exp(g[h]) - 1), q))
            row[f"net_new_p{q}"] = float(np.percentile(nn[h], q))
        row["net_new_basis"] = "vs Jul 31 2026 (12 months)" if h == 4 else ("vs Jul 31 2026" if h == 1 else "vs Oct 31 2026")
        for m in point[h]:
            row[f"point_{m}_yoy_pct_median"] = float(np.median(100 * (np.exp(point[h][m]) - 1)))
            row[f"point_{m}_rr_median"] = float(np.median(R(shift(t, h - 4)) * np.exp(point[h][m])))
        row["p_rr_above_8000"] = float(np.mean(lvl[h] > 8000))
        row["p_rr_above_8500"] = float(np.mean(lvl[h] > 8500))
        row["p_yoy_above_80"] = float(np.mean(100 * (np.exp(g[h]) - 1) > 80))
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    S5.mkdir(parents=True, exist_ok=True)
    p = comps_panel()
    cases = comps_backtest(p, HORIZONS + EXTRA_H)
    cases.to_csv(S5 / "backtest_cases.csv", index=False)
    sel = cases[cases.h.isin(HORIZONS)]
    bt = (sel.assign(ae=lambda d: 100 * d.resid.abs()).groupby(["h", "model"])
          .agg(cases=("ae", "size"), comps=("entity", "nunique"), mae_pp=("ae", "mean")).reset_index())
    per_comp = sel.assign(ae=lambda d: 100 * d.resid.abs()).groupby(["h", "model", "entity"]).ae.mean().unstack("entity").round(2)
    bt = bt.merge(per_comp.reset_index(), on=["h", "model"])
    bt.to_csv(S5 / "backtest.csv", index=False)

    # registered selection rule
    piv = bt.pivot(index="h", columns="model", values="mae_pp")
    m1_wins = all(piv.loc[h, "M1"] < piv.loc[h, b] for h in HORIZONS for b in ("B1", "B2", "B3"))
    registered = {h: "M1" for h in HORIZONS} if m1_wins else {h: piv.loc[h, ["B1", "B2", "B3"]].idxmin() for h in HORIZONS}
    registered[4] = registered[2]
    final = {h: FINAL_BASE for h in HORIZONS + EXTRA_H}

    # Databricks check
    rr = dbx_inputs()
    pairs = m1_pairs(p, HORIZONS + EXTRA_H)
    qe_all = [t for t in rr.index if t.month in (1, 4, 7, 10)] + [pd.Timestamp("2026-10-31")]
    peer = peer_growth_at(sorted(set(qe_all)))
    dbt = dbx_backtest(rr, pairs, peer)
    dbt_sum = dbt.groupby(["h", "model"]).agg(origins=("origin", "size"), mae_pp=("mae_pp_median_draw", "mean")).reset_index()
    dbt_sum.to_csv(S5 / "backtest_dbx.csv", index=False)

    # coefficients on all data available today
    coefs = {h: fit_m1(pairs, pd.Timestamp("2026-12-06"), h) for h in HORIZONS + EXTRA_H}
    pd.DataFrame([{"h": h, "a": ab[0], "b": ab[1], "pairs": int(((pairs.h == h)).sum())} for h, ab in coefs.items()]).to_csv(S5 / "coefficients.csv", index=False)

    # point forecasts from Jul 2026 on every draw
    t = ORIGIN
    R = lambda d: rr.loc[d].values
    yoy_t, qoq_t = np.log(R(t) / R(shift(t, -4))), np.log(R(t) / R(shift(t, -1)))
    rel_t = yoy_t - peer[t]
    peer_next = peer[shift(t, 1)]
    point = {}
    for h in HORIZONS + EXTRA_H:
        b1, b2, b3 = baselines(R(t), R(shift(t, -1)), yoy_t, qoq_t, R(shift(t, h - 4)), h)
        a, b = coefs[h]
        point[h] = {"B1": b1, "B2": b2, "B3": b3, "M1": peer_next + a + b * rel_t}
    from src.models import forecast_c2
    c2_point, rc_cases = forecast_c2.c2_inputs()
    for h in HORIZONS + EXTRA_H:
        point[h]["C2"] = c2_point[h]
    rc_cases.to_csv(S5 / "backtest_cases_c2_refclass.csv", index=False)

    # unstretched ranges, kept for the record
    fan(registered, point, cases, rr, t).to_csv(S5 / "forecast_registered_unstretched.csv", index=False)
    # C2's ranges use the same uncertainty as before: B1's comps residuals and stretch factors, centred on C2's point
    # forecast (DECISIONS.md 2026-12-06). Reference-class residuals, which carry acquisition laps, give a stress version.
    cases_c2 = cases[cases.model == "B1"].assign(model="C2")
    cases_x = pd.concat([cases, cases_c2], ignore_index=True)
    fan(final, point, cases_x, rr, t).to_csv(S5 / "forecast_unstretched.csv", index=False)
    cal = pd.DataFrame([{**calibrate(cases, m, h), "sample": "comps"} for m in ("B1", "M1") for h in HORIZONS + EXTRA_H])
    cal = pd.concat([cal, cal[cal.model == "B1"].assign(model="C2", sample="comps (B1 residuals)")], ignore_index=True)
    cal.to_csv(S5 / "calibration.csv", index=False)
    k = {(r.model, r.h): r.k for r in cal.itertuples()}
    rc = rc_cases.dropna(subset=["resid"])
    k_rc = {("C2", h): calibrate(rc, "C2", h)["k"] for h in HORIZONS + EXTRA_H}
    fan(final, point, rc, rr, t, k_rc).assign(k=lambda f: f.h.map(lambda h: k_rc[("C2", h)])).to_csv(S5 / "forecast_c2_refclass_ranges.csv", index=False)
    fc_reg = fan(registered, point, cases, rr, t, k)
    fc_reg.to_csv(S5 / "forecast_registered.csv", index=False)
    fan({h: "B1" for h in HORIZONS + EXTRA_H}, point, cases, rr, t, k).to_csv(S5 / "forecast_b1.csv", index=False)
    fc = fan(final, point, cases_x, rr, t, k)
    fc.to_csv(S5 / "forecast.csv", index=False)

    # scenario table: bear / base / bull from the final model; the registered model's median as the named downside
    sc = []
    for r, rg in zip(fc.itertuples(), fc_reg.itertuples()):
        for name, src, q, desc in (("Bear", r, 10, "10th percentile of the calibrated range: the base case with a bad miss"),
                                   ("Base", r, 50, "Median of six simple models (C2): growth cools slightly"),
                                   ("Bull", r, 90, "90th percentile of the calibrated range"),
                                   ("Lead fades like peers", rg, 50, "Registered model (momentum + peers), median")):
            sc.append({"id": f"{r.fiscal_quarter}-{name}", "fiscal_quarter": r.fiscal_quarter, "quarter_end": r.quarter_end, "status": r.status,
                       "scenario": name, "model": src.model, "percentile": q, "description": desc,
                       "run_rate": getattr(src, f"rr_p{q}"), "yoy_pct": getattr(src, f"yoy_pct_p{q}"),
                       "net_new": getattr(src, f"net_new_p{q}"), "net_new_basis": r.net_new_basis})
    pd.DataFrame(sc).to_csv(S5 / "scenarios.csv", index=False)
    sp = signposts()
    sp.to_csv(S5 / "signposts.csv", index=False)

    q = lambda f: {r.fiscal_quarter: {"status": r.status, "rr_p10": round(r.rr_p10), "rr_p50": round(r.rr_p50), "rr_p90": round(r.rr_p90),
                                       "yoy_pct_p10": round(r.yoy_pct_p10, 1), "yoy_pct_p50": round(r.yoy_pct_p50, 1), "yoy_pct_p90": round(r.yoy_pct_p90, 1),
                                       "net_new_p50": round(r.net_new_p50)} for r in f.itertuples()}
    summary = {
        "selection": {"m1_beats_all_baselines_both_horizons": bool(m1_wins), "registered": {str(k): v for k, v in registered.items()},
                      "final": {str(k): v for k, v in final.items()},
                      "deviation": "Step 5 rule picked M1; Kate chose B1 (M1 under-forecast Databricks at 20 of 21 origins); the registered direction contest then picked C2 (Kate confirmed 2026-12-06)",
                      "comps_mae_pp": {str(h): {m: round(float(piv.loc[h, m]), 2) for m in MODELS} for h in HORIZONS}},
        "dbx_check_mae_pp": {str(h): {r.model: round(float(r.mae_pp), 2) for r in dbt_sum[dbt_sum.h == h].itertuples()} for h in HORIZONS},
        "jump_off": {"date": str(t.date()), "rr_p50": float(np.median(R(t))), "yoy_pct_p50": float(np.median(100 * (np.exp(yoy_t) - 1))),
                     "peer_yoy_pct_jul26": float(100 * (np.exp(peer[t]) - 1)), "peer_yoy_pct_oct26": float(100 * (np.exp(peer_next) - 1)),
                     "rel_pts_p50": float(np.median(100 * rel_t))},
        "coefficients": {str(h): {"a": round(ab[0], 4), "b": round(ab[1], 4)} for h, ab in coefs.items()},
        "calibration": cal.round(2).to_dict(orient="records"),
        "forecast_final": q(fc),
        "forecast_registered": q(fc_reg),
        "signposts": {r.id: r.lean for r in sp.itertuples()},
    }
    (S5 / "summary.json").write_text(json.dumps(summary, indent=2))
    print(bt.round(2).to_string())
    print(dbt_sum.round(2).to_string())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

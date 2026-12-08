"""Direction contest (research/direction_contest.md, registered in commit 173c0e2).

Scores B1, B2, B3, NN, M1, FADE, C1 and C2 on the reference class (data/processed/refclass/) and on the
rebuilt Databricks quarters (4,000 draws), plus the Snowflake-weighted diagnostic SW on Databricks; applies
the registered decision rule; computes the net-new scenario base rates.

Outputs (data/processed/refclass/): cases.csv (one row per reference-class case and model),
contest_scores.csv, contest_dm.csv, contest_decision.json, scenario_base_rates.csv; and
data/processed/refclass/dbx_contest_path.csv (median-draw forecasts per Databricks origin).

Usage: uv run python -m src.models.direction_contest
"""
import json

import numpy as np
import pandas as pd

from src.models import forecast as F
from src.models import phase0_tests as P0

RC = F.PROCESSED / "refclass"
H = (1, 2)
SINGLE = ("B1", "B2", "B3", "NN", "M1", "FADE")
MODELS = SINGLE + ("C1", "C2")
MIN_TRAIN = 30


# ---------- panel ----------
def panel(members_only=True) -> pd.DataFrame:
    p = pd.read_csv(RC / "revenue_quarterly.csv", parse_dates=["end"])
    m = pd.read_csv(RC / "members.csv")
    keep = set(m[m.keep.astype(str) == "True"].ticker) if members_only else set(m.ticker)
    p = p[p.ticker.isin(keep)].sort_values(["ticker", "end"]).drop_duplicates(["ticker", "end"])
    p = p[p.revenue > 0].copy()
    # parser guard: a quarter at least 3x both neighbours is an annual figure filed under a quarterly period
    g = p.groupby("ticker").revenue
    spike = (p.revenue >= 3 * g.shift(1)) & (p.revenue >= 3 * g.shift(-1))
    if members_only:
        p[spike][["ticker", "end", "revenue", "tag"]].to_csv(RC / "dropped_spikes.csv", index=False)
    p = p[~spike]
    p["cq"] = (p.end - pd.Timedelta(days=45)).dt.to_period("Q")
    p = p.drop_duplicates(["ticker", "cq"], keep="last")
    out = []
    for t, g in p.groupby("ticker"):
        g = g.set_index("cq").sort_index()
        full = pd.period_range(g.index.min(), g.index.max(), freq="Q")
        g = g.reindex(full)
        g["ticker"] = t
        R = g.revenue
        g["rr"] = R * 4 / 1e6
        g["yoy"] = np.log(R / R.shift(4))
        g["qoq"] = np.log(R / R.shift(1))
        out.append(g.rename_axis("cq").reset_index())
    d = pd.concat(out, ignore_index=True)
    return d


def peer_series(d: pd.DataFrame) -> pd.DataFrame:
    """Leave-one-out median YoY of the reference class at each calendar quarter, per company; and the all-company median."""
    w = d.pivot_table(index="cq", columns="ticker", values="yoy")
    loo = {t: w.drop(columns=t).median(axis=1, skipna=True) for t in w.columns}
    allm = w.median(axis=1, skipna=True)
    cnt = w.notna().sum(axis=1)
    return loo, allm, cnt


# ---------- model pieces ----------
def nn_forecast(R, h):
    """R: dict offset -> revenue (scalar or array), offsets 0, -1, ..., -8, and h-4 for the year-ago target.
    Next net-new = net-new a year earlier x (TTM net-new / TTM net-new a year earlier)."""
    ttm, ttm_ya = R[0] - R[-4], R[-4] - R[-8]
    g = np.where(ttm_ya > 0, ttm / np.where(ttm_ya > 0, ttm_ya, 1), np.nan)
    lvl = R[0]
    for k in range(1, h + 1):
        lvl = lvl + (R[k - 4] - R[k - 5]) * g
    b2 = R[0] + h * (R[0] - R[-1])
    lvl = np.where(np.isfinite(lvl) & (lvl > 0), lvl, b2)
    return np.log(lvl / R[h - 4])


def ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def shrink_intercepts(train: pd.DataFrame, resid: np.ndarray):
    """Empirical-Bayes company intercepts from pooled-OLS residuals: weight n / (n + s2e / s2u)."""
    df = pd.DataFrame({"ticker": train.ticker.values, "e": resid})
    s2e = float(np.var(resid, ddof=1))
    g = df.groupby("ticker").e.agg(["mean", "size"])
    s2u = max(float(np.var(g["mean"], ddof=1) - s2e / g["size"].mean()), 1e-6) if len(g) > 1 else 1e-6
    return s2e, s2u, {t: r["mean"] * r["size"] / (r["size"] + s2e / s2u) for t, r in g.iterrows()}


# ---------- reference-class backtest ----------
def refclass_cases(d: pd.DataFrame, yoy_min=0.30) -> pd.DataFrame:
    loo, allm, cnt = peer_series(d)
    L = {(r.ticker, r.cq): r for r in d.itertuples()}
    # training pairs for M1 and FADE: every Databricks-like origin with an observed target
    pairs = []
    for r in d.itertuples():
        if not (r.rr >= 1000 and r.yoy >= yoy_min) or pd.isna(r.yoy):
            continue
        for h in H:
            tg = L.get((r.ticker, r.cq + h))
            if tg is None or pd.isna(tg.yoy):
                continue
            pt, ph = loo[r.ticker].get(r.cq), loo[r.ticker].get(r.cq + h)
            pairs.append({"ticker": r.ticker, "origin": r.cq, "target": r.cq + h, "h": h, "yoy": r.yoy, "lrr": np.log(r.rr),
                          "rel": r.yoy - pt if pt is not None else np.nan, "rel_y": tg.yoy - ph if ph is not None else np.nan, "y": tg.yoy})
    pairs = pd.DataFrame(pairs)
    rows = []
    for r in d.itertuples():
        if not (r.rr >= 1000 and r.yoy >= yoy_min) or pd.isna(r.yoy):
            continue
        hist = [L.get((r.ticker, r.cq - k)) for k in range(0, 9)]
        if any(x is None or pd.isna(x.revenue) for x in hist):
            continue
        for h in H:
            tg, ya = L.get((r.ticker, r.cq + h)), L.get((r.ticker, r.cq + h - 4))
            if tg is None or pd.isna(tg.yoy) or ya is None or pd.isna(ya.revenue):
                continue
            tr = pairs[(pairs.h == h) & (pairs.target <= r.cq)]
            tr_m = tr.dropna(subset=["rel", "rel_y"])
            pt, pn = loo[r.ticker].get(r.cq), loo[r.ticker].get(r.cq + 1)
            if len(tr) < MIN_TRAIN or len(tr_m) < MIN_TRAIN or pt is None or pn is None or pd.isna(pt) or pd.isna(pn):
                continue
            Rv = {-k: hist[k].revenue for k in range(9)}
            for k in range(1, h + 1):
                Rv[k - 4] = L[(r.ticker, r.cq + k - 4)].revenue
                Rv[k - 5] = L[(r.ticker, r.cq + k - 5)].revenue
            Rv[h - 4] = ya.revenue
            b1, b2, b3 = F.baselines(r.revenue, hist[1].revenue, r.yoy, r.qoq, ya.revenue, h)
            nn = float(nn_forecast(Rv, h))
            a, b = ols(np.c_[np.ones(len(tr_m)), tr_m.rel], tr_m.rel_y.values)
            m1 = pn + a + b * (r.yoy - pt)
            X = np.c_[np.ones(len(tr)), tr.yoy, tr.lrr]
            beta = ols(X, tr.y.values)
            _, _, ints = shrink_intercepts(tr, tr.y.values - X @ beta)
            fade = beta[0] + beta[1] * r.yoy + beta[2] * np.log(r.rr) + ints.get(r.ticker, 0.0)
            fc = {"B1": b1, "B2": b2, "B3": b3, "NN": nn, "M1": m1, "FADE": fade}
            fc["C1"] = (b1 + m1 + fade) / 3
            fc["C2"] = float(np.median([fc[m] for m in SINGLE]))
            for m, v in fc.items():
                rows.append({"ticker": r.ticker, "origin": str(r.cq), "date": str(r.cq), "h": h, "model": m, "origin_yoy": r.yoy, "origin_rr": r.rr,
                             "forecast": float(v), "actual": tg.yoy, "resid": tg.yoy - float(v)})
    return pd.DataFrame(rows), pairs


def score_refclass(cases: pd.DataFrame, label: str):
    sc, dm = [], []
    for h in H:
        w = cases[cases.h == h].pivot_table(index=["ticker", "date"], columns="model", values="resid").dropna()
        for m in MODELS:
            sc.append({"sample": label, "h": h, "model": m, "cases": len(w), "dates": w.index.get_level_values("date").nunique(),
                       "mae_pp": 100 * w[m].abs().mean(), "bias_pp": 100 * w[m].mean()})
            for base in ("B1", "M1"):
                if m == base:
                    continue
                s = (100 * (w[base].abs() - w[m].abs())).groupby(level="date").mean().sort_index()
                t, p, n = P0.dm(s.values, h)
                dm.append({"sample": label, "h": h, "vs": base, "model": m, "dates": n, "mean_gain_pp": s.mean(), "stat": t, "p": p})
    return sc, dm


# ---------- Databricks ----------
def dbx(pairs_rc: pd.DataFrame, allm: pd.Series, live: bool = False):
    """Backtest cases on the rebuilt path; with live=True, the forecasts from the Jul 2026 origin instead (no actual)."""
    rr = F.dbx_inputs()
    R = lambda d: rr.loc[d].values
    qe = [t for t in rr.index if t.month in (1, 4, 7, 10)]
    cqof = lambda t: (pd.Timestamp(t) - pd.Timedelta(days=45)).to_period("Q")
    # Snowflake-weighted diagnostic uses the Step 5 peers and coefficients
    p5 = F.comps_panel()
    pairs5 = F.m1_pairs(p5, F.HORIZONS)
    peer5 = F.peer_growth_at(sorted(set(qe + [pd.Timestamp("2026-10-31")])))
    snow = pd.read_csv(F.PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    snow = snow[snow.ticker == "SNOW"].set_index("end").revenue
    snow_yoy = {e: np.log(snow[e] / snow[snow.index[(abs((snow.index - (e - pd.DateOffset(years=1))).days) <= 10)][0]])
                for e in snow.index if any(abs((snow.index - (e - pd.DateOffset(years=1))).days) <= 10)}
    near_snow = lambda t: next((v for e, v in snow_yoy.items() if abs((e - t).days) <= 45), np.nan)
    sw_peer = lambda t: 0.5 * near_snow(t) + 0.5 * peer5.get(t, np.nan)

    out = []
    fade_hist = {h: [] for h in H}          # (target, resid array) for Databricks' own intercept
    for t in qe:
        for h in H:
            tt = F.shift(t, h)
            if F.shift(t, -8) < rr.index.min() or (tt > F.LAST_TARGET and not (live and t == F.ORIGIN)):
                continue
            tr = pairs_rc[(pairs_rc.h == h) & (pairs_rc.target <= cqof(t))]
            tr_m = tr.dropna(subset=["rel", "rel_y"])
            pt, pn = allm.get(cqof(t)), allm.get(cqof(t) + 1)
            if len(tr) < MIN_TRAIN or pd.isna(pt) or pd.isna(pn):
                continue
            yoy, qoq = np.log(R(t) / R(F.shift(t, -4))), np.log(R(t) / R(F.shift(t, -1)))
            act = np.log(R(tt) / R(F.shift(t, h - 4))) if tt in rr.index and tt <= F.LAST_TARGET else np.full(rr.shape[1], np.nan)
            b1, b2, b3 = F.baselines(R(t), R(F.shift(t, -1)), yoy, qoq, R(F.shift(t, h - 4)), h)
            Rv = {k: R(F.shift(t, k)) for k in range(-8, 1)}
            Rv[h - 4] = R(F.shift(t, h - 4))
            nn = nn_forecast(Rv, h)
            a, b = ols(np.c_[np.ones(len(tr_m)), tr_m.rel], tr_m.rel_y.values)
            m1 = pn + a + b * (yoy - pt)
            X = np.c_[np.ones(len(tr)), tr.yoy, tr.lrr]
            beta = ols(X, tr.y.values)
            s2e, s2u, _ = shrink_intercepts(tr, tr.y.values - X @ beta)
            own = [e for (tg, e) in fade_hist[h] if tg <= t]
            pooled = beta[0] + beta[1] * yoy + beta[2] * np.log(R(t))
            if own:
                n = len(own)
                pooled = pooled + np.mean(own, axis=0) * n / (n + s2e / s2u)
            if np.isfinite(act).all():
                fade_hist[h].append((tt, act - (beta[0] + beta[1] * yoy + beta[2] * np.log(R(t)))))
            fc = {"B1": b1, "B2": b2, "B3": b3, "NN": nn, "M1": m1, "FADE": pooled}
            fc["C1"] = (b1 + m1 + pooled) / 3
            fc["C2"] = np.median(np.vstack([fc[m] for m in SINGLE]), axis=0)
            ab5 = F.fit_m1(pairs5, t, h)
            if ab5 is not None and t in peer5.index and not pd.isna(sw_peer(t)) and not pd.isna(sw_peer(F.shift(t, 1))):
                fc["SW"] = sw_peer(F.shift(t, 1)) + ab5[0] + ab5[1] * (yoy - sw_peer(t))
            out.append({"origin": t, "target": tt, "h": h, "actual": act, **fc})
    return [c for c in out if c["origin"] == F.ORIGIN] if live else [c for c in out if np.isfinite(c["actual"]).all()]


def score_dbx(dc):
    sc, dm, path = [], [], []
    for h in H:
        cs = sorted([c for c in dc if c["h"] == h and "SW" in c], key=lambda c: c["origin"])
        A = np.array([c["actual"] for c in cs])
        for c in cs:
            path.append({"id": f"{c['origin'].date()}-h{h}", "origin": c["origin"].date(), "target": c["target"].date(), "h": h,
                         "actual_pct": 100 * float(np.median(c["actual"])), **{f"{m}_pct": 100 * float(np.median(c[m])) for m in MODELS + ("SW",)}})
        for m in MODELS + ("SW",):
            E = A - np.array([c[m] for c in cs])
            sc.append({"sample": "databricks", "h": h, "model": m, "cases": len(cs), "dates": len(cs),
                       "mae_pp": 100 * float(np.median(np.abs(E).mean(axis=0))), "bias_pp": 100 * float(np.median(E.mean(axis=0)))})
            for base in ("B1", "M1"):
                if m == base:
                    continue
                Eb = A - np.array([c[base] for c in cs])
                Dm = 100 * (np.abs(Eb) - np.abs(E))
                res = np.array([P0.dm(Dm[:, j], h) for j in range(Dm.shape[1])])
                mean_d = Dm.mean(axis=0)
                jm = int(np.argsort(mean_d)[len(mean_d) // 2])
                dm.append({"sample": "databricks", "h": h, "vs": base, "model": m, "dates": len(cs), "mean_gain_pp": float(mean_d[jm]),
                           "stat": float(res[jm, 0]), "p": float(res[jm, 1]), "p_share_draws_lt05": float(np.mean(res[:, 1] < 0.05))})
    return sc, dm, path


# ---------- decision ----------
def decide(sc: pd.DataFrame, dm: pd.DataFrame) -> dict:
    rc = sc[sc["sample"] == "refclass"].set_index(["model", "h"]).mae_pp
    db = sc[sc["sample"] == "databricks"].set_index(["model", "h"]).mae_pp
    d = dm.set_index(["sample", "vs", "model", "h"])
    qual = []
    for m in MODELS:
        if m == "B1":
            continue
        beats = all(d.loc[("refclass", "B1", m, h), "p"] < 0.05 and d.loc[("refclass", "B1", m, h), "mean_gain_pp"] > 0 for h in H)
        ok_dbx = all(db.loc[(m, h)] <= db.loc[("B1", h)] + 1.0 for h in H)
        if beats and ok_dbx:
            qual.append(m)
    base = min(qual, key=lambda m: rc.loc[(m, 1)] + rc.loc[(m, 2)]) if qual else "B1"
    down = "M1"
    for m in ("FADE", "C1"):
        if all(d.loc[("refclass", "M1", m, h), "p"] < 0.05 and d.loc[("refclass", "M1", m, h), "mean_gain_pp"] > 0 for h in H):
            down = m if down == "M1" or rc.loc[(m, 1)] + rc.loc[(m, 2)] < rc.loc[(down, 1)] + rc.loc[(down, 2)] else down
    return {"base": base, "base_qualifiers": qual, "downside": down}


# ---------- scenario base rates ----------
def base_rates(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t, g in d.groupby("ticker"):
        g = g.sort_values("cq").reset_index(drop=True)
        nn = g.revenue.diff() * 4 / 1e6          # net-new run-rate, $M
        for i in range(8, len(g) - 1):
            r = g.loc[i]
            if pd.isna(r.yoy) or not (r.rr >= 1000 and r.yoy >= np.log(1.5)):
                continue
            past = nn.iloc[i - 7:i + 1]
            if past.isna().any() or pd.isna(nn.iloc[i + 1]):
                continue
            rec = past.max()
            if nn.iloc[i] < rec:                       # origin must be a record net-new quarter
                continue
            avg4 = nn.iloc[i - 3:i + 1].mean()
            nxt = nn.iloc[i + 1]
            bucket = "a: at least 1.25x the record" if nxt >= 1.25 * rec else ("b: between the trailing-year average and 1.25x the record" if nxt >= avg4 else "c: below the trailing-year average")
            rows.append({"ticker": t, "cq": str(r.cq), "rr": r.rr, "yoy_pct": 100 * (np.exp(r.yoy) - 1), "record_nn": rec, "avg4_nn": avg4, "next_nn": nxt, "bucket": bucket})
    return pd.DataFrame(rows)


def main() -> None:
    d = panel()
    cases, pairs = refclass_cases(d)
    cases.to_csv(RC / "cases.csv", index=False, float_format="%.5f")
    sc, dm = score_refclass(cases, "refclass")
    s2, d2 = score_refclass(cases[cases.origin_yoy >= np.log(1.5)], "refclass_yoy50")
    dall = panel(members_only=False)
    c3, _ = refclass_cases(dall)
    s3, d3 = score_refclass(c3, "refclass_all_sic")
    _, allm, _ = peer_series(d)
    dc = dbx(pairs, allm)
    s4, d4, path = score_dbx(dc)
    sc = pd.DataFrame(sc + s2 + s3 + s4)
    dm = pd.DataFrame(dm + d2 + d3 + d4)
    sc.insert(0, "id", sc["sample"] + "-h" + sc.h.astype(str) + "-" + sc.model)
    dm.insert(0, "id", dm["sample"] + "-h" + dm.h.astype(str) + "-" + dm.model + "-vs-" + dm.vs)
    sc.to_csv(RC / "contest_scores.csv", index=False, float_format="%.4f")
    dm.to_csv(RC / "contest_dm.csv", index=False, float_format="%.4f")
    pd.DataFrame(path).to_csv(RC / "dbx_contest_path.csv", index=False, float_format="%.3f")
    dec = decide(sc, dm)
    live = dbx(pairs, allm, live=True)
    rr = F.dbx_inputs()
    lv = []
    for c in live:
        ya = rr.loc[F.shift(c["origin"], c["h"] - 4)].values
        for m in MODELS + ("SW",):
            if m not in c:
                continue
            lvl = ya * np.exp(c[m])
            lv.append({"id": f"h{c['h']}-{m}", "target": str(c["target"].date()), "h": c["h"], "model": m,
                       "yoy_pct_p50": 100 * (np.exp(np.median(c[m])) - 1), "rr_p50": float(np.median(lvl))})
    pd.DataFrame(lv).to_csv(RC / "dbx_live_forecasts.csv", index=False, float_format="%.3f")
    print(pd.DataFrame(lv).pivot_table(index="model", columns="h", values=["rr_p50", "yoy_pct_p50"]).round(1).to_string())
    br = base_rates(d)
    br.to_csv(RC / "scenario_base_rates.csv", index=False, float_format="%.3f")
    shares = br.bucket.value_counts(normalize=True).sort_index()
    dec.update({"refclass_companies": int(cases.ticker.nunique()), "refclass_cases_h1": int((cases[cases.h == 1].model == "B1").sum()),
                "refclass_dates_h1": int(cases[cases.h == 1].date.nunique()), "scenario_origins": len(br),
                "scenario_companies": int(br.ticker.nunique()) if len(br) else 0, "scenario_shares": shares.round(3).to_dict()})
    (RC / "contest_decision.json").write_text(json.dumps(dec, indent=2))
    pd.set_option("display.width", 220)
    print(sc.pivot_table(index="model", columns=["sample", "h"], values="mae_pp").round(2).to_string())
    print(dm[dm.vs == "B1"].pivot_table(index="model", columns=["sample", "h"], values="p").round(3).to_string())
    print(json.dumps(dec, indent=2))


if __name__ == "__main__":
    main()

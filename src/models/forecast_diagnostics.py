"""Step 5 diagnostics for the analyst review (dashboard tab 4). None of these choose the model; they
test how far to trust the one chosen (research/step5_results.md).

1. Each model's forecast against the rebuilt Databricks path at every backtest origin (median draw).
2. Error, bias and 80%-interval coverage per model and horizon, on comps and on Databricks.
   Coverage on comps uses only residuals whose target date is before the origin (>= 20 of them);
   on Databricks it uses all comps residuals (Databricks is never in them).
3. Is M1 better than B1 on comps by more than chance? Mean loss difference, with a t statistic from
   the per-date means (cases at the same date are not independent).
4. Base effect: the net-new ARR each forecast implies, against the rebuilt history.
5. Equal-weight average of B1 and M1, scored the same way. A diagnostic, not a registered candidate.

Outputs: data/processed/step5/diag_dbx_path.csv, diag_models.csv, diag_netnew.csv, diagnostics.json

Usage: uv run python -m src.models.forecast_diagnostics
"""
import json

import numpy as np
import pandas as pd

from src.models import forecast as F

S5 = F.S5


def dbx_cases(rr, pairs, peer):
    R = lambda d: rr.loc[d].values
    out = []
    for t in [t for t in rr.index if t.month in (1, 4, 7, 10) and t <= F.LAST_TARGET]:
        for h in F.HORIZONS:
            tt, ya, pv, ty = F.shift(t, h), F.shift(t, h - 4), F.shift(t, -1), F.shift(t, -4)
            if tt > F.LAST_TARGET or min(ya, pv, ty) < rr.index.min() or t not in peer.index or F.shift(t, 1) not in peer.index:
                continue
            ab = F.fit_m1(pairs, t, h)
            if ab is None:
                continue
            y, q, act = np.log(R(t) / R(ty)), np.log(R(t) / R(pv)), np.log(R(tt) / R(ya))
            b1, b2, b3 = F.baselines(R(t), R(pv), y, q, R(ya), h)
            m1 = peer[F.shift(t, 1)] + ab[0] + ab[1] * (y - peer[t])
            fc = {"B1": b1, "B2": b2, "B3": b3, "M1": m1, "AVG": (b1 + m1) / 2}
            out.append({"origin": t, "target": tt, "h": h, "actual": act, **fc})
    return out


def main() -> None:
    p = F.comps_panel()
    cases = pd.read_csv(S5 / "backtest_cases.csv", parse_dates=["origin"])
    cases = cases[cases.h.isin(F.HORIZONS)]
    # add the average as a model on comps
    w = cases.pivot_table(index=["entity", "origin", "h"], columns="model", values=["forecast", "actual"])
    avg = pd.DataFrame({"forecast": (w[("forecast", "B1")] + w[("forecast", "M1")]) / 2, "actual": w[("actual", "B1")]}).reset_index()
    avg["model"], avg["resid"] = "AVG", avg.actual - avg.forecast
    cases = pd.concat([cases, avg[cases.columns]], ignore_index=True)

    rr = F.dbx_inputs()
    pairs = F.m1_pairs(p, F.HORIZONS + F.EXTRA_H)
    qe = [t for t in rr.index if t.month in (1, 4, 7, 10)] + [pd.Timestamp("2026-10-31")]
    peer = F.peer_growth_at(sorted(set(qe)))
    dc = dbx_cases(rr, pairs, peer)
    models = ("B1", "B2", "B3", "M1", "AVG")

    # 1. path
    path = []
    for c in dc:
        row = {"id": f"{c['origin']:%Y-%m-%d}-h{c['h']}", "origin": f"{c['origin']:%Y-%m-%d}", "target": f"{c['target']:%Y-%m-%d}",
               "fiscal_quarter": F.fiscal_quarter(c["target"]), "h": c["h"], "actual_pct": 100 * (np.exp(np.median(c["actual"])) - 1)}
        for m in models:
            row[f"{m}_pct"] = 100 * (np.exp(np.median(c[m])) - 1)
        path.append(row)
    pd.DataFrame(path).to_csv(S5 / "diag_dbx_path.csv", index=False)

    # 2. error, bias, coverage
    rows = []
    for m in models:
        for h in F.HORIZONS:
            x = cases[(cases.model == m) & (cases.h == h)].sort_values("origin")
            cov = []
            for r in x.itertuples():
                past = x[x.origin <= F.shift(r.origin, -h)].resid
                if len(past) >= 20:
                    lo, hi = np.percentile(past, [10, 90])
                    cov.append(lo <= r.resid <= hi)
            lo, hi = np.percentile(x.resid, [10, 90])
            d = [c for c in dc if c["h"] == h]
            err = np.array([np.median(np.abs(c["actual"] - c[m])) for c in d])
            bias = np.array([np.median(c["actual"] - c[m]) for c in d])
            dcov = [lo <= np.median(c["actual"]) - np.median(c[m]) <= hi for c in d]
            rows.append({"id": f"{m}-h{h}", "model": m, "name": F.NAMES.get(m, "Average of B1 and M1 (diagnostic)"), "h": h,
                         "comps_cases": len(x), "comps_mae_pp": 100 * x.resid.abs().mean(), "comps_bias_pp": 100 * x.resid.mean(),
                         "comps_cov80_pct": 100 * float(np.mean(cov)), "comps_cov_cases": len(cov),
                         "dbx_origins": len(d), "dbx_mae_pp": 100 * err.mean(), "dbx_bias_pp": 100 * bias.mean(),
                         "dbx_too_low": int((bias > 0).sum()), "dbx_cov80_pct": 100 * float(np.mean(dcov))})
    dm = pd.DataFrame(rows)
    # calibrated ranges (research/step5_results.md section 6): comps coverage from the calibration, Databricks coverage as the check
    cal = pd.read_csv(S5 / "calibration.csv")
    cal = cal[cal.h.isin(F.HORIZONS)]
    for r in cal[cal.model.isin(["B1", "M1"])].itertuples():
        x = cases[(cases.model == r.model) & (cases.h == r.h)]
        med, lo, hi = np.percentile(x.resid, [50, 10, 90])
        lo, hi = med + r.k * (lo - med), med + r.k * (hi - med)
        d = [c for c in dc if c["h"] == r.h]
        i = (dm.model == r.model) & (dm.h == r.h)
        dm.loc[i, "k"] = r.k
        dm.loc[i, "comps_cov80_cal_pct"] = r.cov80_after_pct
        dm.loc[i, "dbx_cov80_cal_pct"] = 100 * float(np.mean([lo <= np.median(c["actual"]) - np.median(c[r.model]) <= hi for c in d]))
    dm.to_csv(S5 / "diag_models.csv", index=False)

    # 3. M1 vs B1 on comps
    sig = {}
    for h in F.HORIZONS:
        a = cases[cases.h == h].pivot_table(index=["entity", "origin"], columns="model", values="resid")
        d = 100 * (a.B1.abs() - a.M1.abs())
        g = d.groupby(level="origin").mean()
        sig[str(h)] = {"mean_gain_pp": float(d.mean()), "cases": int(len(d)), "dates": int(len(g)),
                       "t_by_date": float(g.mean() / (g.std(ddof=1) / np.sqrt(len(g)))), "share_cases_m1_better": float((d > 0).mean())}

    # 4. base effect
    q = pd.read_csv(F.PROCESSED / "step2" / "databricks_quarterly.csv")
    q = q[(q.period_end >= "2024-10-31") & (q.period_end <= "2026-07-31")]
    fc = pd.read_csv(S5 / "forecast.csv")
    reg = pd.read_csv(S5 / "forecast_registered.csv")
    b1f = pd.read_csv(S5 / "forecast_b1.csv")
    nn = [{"id": r.fiscal_quarter, "fiscal_quarter": r.fiscal_quarter, "period_end": r.period_end, "kind": "Rebuilt history",
           "net_new_p50": r.net_new_p50, "net_new_p10": r.net_new_p10, "net_new_p90": r.net_new_p90, "yoy_pct_p50": r.yoy_pct_p50} for r in q.itertuples()]
    for src, kind in ((reg, "Downside (lead fades like peers)"), (fc, "Base case (C2)"), (b1f, "Growth holds (B1)")):
        for r in src[src.h.isin(F.HORIZONS)].itertuples():
            nn.append({"id": f"{r.fiscal_quarter}-{kind.split(' (')[0]}", "fiscal_quarter": r.fiscal_quarter, "period_end": r.quarter_end, "kind": kind,
                       "net_new_p50": r.net_new_p50, "net_new_p10": r.net_new_p10, "net_new_p90": r.net_new_p90, "yoy_pct_p50": r.yoy_pct_p50})
    pd.DataFrame(nn).to_csv(S5 / "diag_netnew.csv", index=False)

    last_nn = float(q[q.period_end == "2026-07-31"].net_new_p50.iloc[0])
    yago = float(q[q.period_end == "2025-10-31"].net_new_p50.iloc[0])
    out = {"m1_vs_b1_comps": sig,
           "base_effect": {"net_new_q2_fy27_p50": last_nn, "net_new_q3_fy26_p50": yago,
                           "base_case_net_new_q3_fy27_p50": float(fc.net_new_p50.iloc[0]), "downside_net_new_q3_fy27_p50": float(reg.net_new_p50.iloc[0]),
                           "growth_holds_net_new_q3_fy27_p50": float(b1f.net_new_p50.iloc[0])},
           "models": dm.round(2).to_dict(orient="records")}
    (S5 / "diagnostics.json").write_text(json.dumps(out, indent=2, default=float))
    print(dm.round(2).to_string())
    print(json.dumps(sig, indent=2))
    print(json.dumps(out["base_effect"], indent=2))


if __name__ == "__main__":
    main()

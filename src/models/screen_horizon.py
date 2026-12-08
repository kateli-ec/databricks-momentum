"""Four-quarter-ahead test (research/step3_candidates.md section 12, written before this ran).

Question: does a signal's YoY growth today help predict a company's growth relative to peers four
quarters from now, beyond today's relative growth?

Comps (primary): pooled rolling origin by forecast date t across Snowflake, MongoDB, Datadog,
Elastic, Confluent. Baseline y_i,t+4 = a_i + b*y_i,t; candidate adds c*x_i,t. Each fit uses only
pairs whose target quarter had ended by t. Pass: pooled MAE <= 0.98 x baseline, better at >= 60%
of >= 3 comps.
Databricks (indicative): same models on the 4,000 rebuilt-revenue draws, >= 8 training pairs;
pass if lower MAE in >= 50% of draws.

One specification per family: the relative variant frozen in the original stage 1, else share of
peers (sum). No search over variants or leads.

Outputs: data/processed/step3/hz_panel.csv (comps and Databricks columns), hz_summary.json
Usage: uv run python -m src.models.screen_horizon
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED
from src.models.screen_extended import dbx_targets

S3 = PROCESSED / "step3"
H = 4
RATIO, WIN_SHARE, MIN_COMPS, DBX_SHARE = 0.98, 0.60, 3, 0.50
MIN_TRAIN_ROWS, MIN_TRAIN_MONTHS, DBX_MIN_TRAIN = 12, 36, 8
FAMILIES = ["pypi_client", "npm", "wikipedia", "trends", "hn_mentions", "hn_hiring",
            "pypi_desktop", "sec_mentions", "pypi_basket", "github_repos"]


# Families with no stage-1 relative choice use share of peers (sum). Clarification made after the first
# run, before any basket result existed: the basket family has no plain "share_peers" variant (only
# pip and all-installer sums), so it uses the pip sum, as the PyPI client signal does.
FALLBACK = {"trends": "share_peers", "pypi_basket": "share_peers_pip"}


def _shift(d, quarters: int):
    return (d + pd.DateOffset(months=3 * quarters)) + pd.offsets.MonthEnd(0)


def specs() -> pd.DataFrame:
    ch = pd.read_csv(S3 / "screen_stage1_choice.csv")
    ch = ch[ch.kind == "relative"].set_index("family")
    rows = [{"family": f, "variant": ch.loc[f, "variant"] if f in ch.index else FALLBACK[f],
             "source": "original stage-1 choice" if f in ch.index else "primary variant (no stage-1 choice)"} for f in FAMILIES]
    return pd.DataFrame(rows)


def horizon_rows(tgt: pd.DataFrame, x: pd.DataFrame) -> pd.DataFrame:
    """tgt: entity, quarter_end, y. x: entity, quarter_end, x (signal at the forecast date).
    Returns entity, t (forecast date), T (target date = t + 4 quarters), y (at T), ylag (at t), x (at t)."""
    now = tgt.rename(columns={"quarter_end": "t", "y": "ylag"})
    fut = tgt.rename(columns={"quarter_end": "T"})
    fut["t"] = _shift(fut["T"], -H)
    r = now.merge(fut, on=["entity", "t"]).merge(x.rename(columns={"quarter_end": "t"}), on=["entity", "t"])
    return r.dropna().sort_values(["t", "entity"])


def panel_test(rows: pd.DataFrame) -> dict | None:
    if rows.empty:
        return None
    ents = sorted(rows.entity.unique())
    start = rows["T"].min() + pd.DateOffset(months=MIN_TRAIN_MONTHS)
    D = lambda d: np.column_stack([(np.asarray(d.entity, dtype=object)[:, None] == np.array(ents)[None, :]).astype(float), d.ylag.values])
    errs, gap = [], []
    for origin in sorted(rows.t.unique()):
        if origin < start:
            continue
        tr, te = rows[rows["T"] <= origin], rows[rows.t == origin]
        te = te[te.entity.isin(tr.entity.unique())]
        if te.empty or len(tr) < MIN_TRAIN_ROWS:
            continue
        gap.append((tr["T"].max() - origin).days)  # must be <= 0: no target after the forecast date
        for cand in (False, True):
            Xtr, Xte = D(tr), D(te)
            if cand:
                Xtr, Xte = np.column_stack([Xtr, tr.x.values]), np.column_stack([Xte, te.x.values])
            beta = np.linalg.lstsq(Xtr, tr.y.values, rcond=None)[0]
            for ent, e in zip(te.entity.values, np.abs(te.y.values - Xte @ beta)):
                errs.append({"entity": ent, "cand": cand, "err": e})
    if not errs:
        return None
    E = pd.DataFrame(errs)
    by = E.pivot_table(index="entity", columns="cand", values="err", aggfunc="mean")
    base, cand = E[~E.cand].err.mean(), E[E.cand].err.mean()
    wins = int((by[True] < by[False]).sum())
    return {"n_forecasts": int((~E.cand).sum()), "n_comps_tested": int(len(by)), "mae_base_pp": 100 * base,
            "mae_signal_pp": 100 * cand, "ratio": cand / base, "comps_better": wins, "max_train_gap_days": int(max(gap)),
            "per_comp": "; ".join(f"{e} {100 * r[False]:.1f}->{100 * r[True]:.1f}" for e, r in by.iterrows()),
            "passes": bool(cand / base <= RATIO and wins / len(by) >= WIN_SHARE and len(by) >= MIN_COMPS)}


def dbx_test(y: pd.DataFrame, x: pd.Series) -> dict:
    """y: quarters x draws (relative YoY). x: signal YoY by quarter end. Rolling, >= 8 training pairs,
    each fit only on pairs whose target quarter had ended by the forecast date."""
    t = [d for d in y.index if _shift(d, H) in y.index and d in x.index and np.isfinite(x.loc[d])]
    T = [_shift(d, H) for d in t]
    if len(t) <= DBX_MIN_TRAIN:
        return {"dbx_pairs": len(t), "dbx_tests": 0}
    yt, yl, xv = y.loc[T].values, y.loc[t].values, x.loc[t].values
    S = yt.shape[1]
    eb, ec = [], []
    for k in range(len(t)):
        tr = [j for j in range(len(t)) if T[j] <= t[k]]
        if len(tr) < DBX_MIN_TRAIN:
            continue
        for cand, store in ((False, eb), (True, ec)):
            cols = [np.ones((len(tr), S)), yl[tr]] + ([np.repeat(xv[tr, None], S, axis=1)] if cand else [])
            new = [np.ones(S), yl[k]] + ([np.repeat(xv[k], S)] if cand else [])
            X = np.stack(cols, axis=-1).transpose(1, 0, 2)
            Y = yt[tr].T[..., None]
            beta = np.linalg.solve(X.transpose(0, 2, 1) @ X + 1e-9 * np.eye(X.shape[-1]), X.transpose(0, 2, 1) @ Y)[..., 0]
            store.append(np.abs(yt[k] - (beta * np.stack(new, axis=-1)).sum(axis=1)))
    if not eb:
        return {"dbx_pairs": len(t), "dbx_tests": 0}
    b, c = np.mean(eb, axis=0), np.mean(ec, axis=0)
    return {"dbx_pairs": len(t), "dbx_tests": len(eb), "dbx_share_improved": float(np.mean(c < b)),
            "dbx_mae_base_pp": 100 * float(np.median(b)), "dbx_mae_signal_pp": 100 * float(np.median(c))}


def label(passes: bool, dbx_ok: bool | None) -> str:
    if passes and dbx_ok:
        return "medium-term indicator: passes the 4-quarter test"
    if passes:
        return "4-quarter evidence on comps only"
    return "tracked, not predictive"


def main() -> None:
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    q = q[q.entity == "DBX"]
    tgt = (c[["entity", "quarter_end", "rel_rev_yoy_log"]].drop_duplicates(["entity", "quarter_end"]).dropna()
           .rename(columns={"rel_rev_yoy_log": "y"}))
    ydbx = dbx_targets()["yoy"]["rel"]
    comp_c = pd.read_csv(S3 / "ext_composite_comps.csv", parse_dates=["quarter_end"])
    comp_d = pd.read_csv(S3 / "ext_composite_dbx.csv", parse_dates=["quarter_end"])

    sp = specs()
    sp = pd.concat([sp, pd.DataFrame([{"family": "composite", "variant": "equal_weight_z", "source": "section 10D index"}])])
    out = []
    for s in sp.itertuples():
        if s.family == "composite":
            x = comp_c[comp_c.target == "yoy"][["entity", "quarter_end", "v"]].rename(columns={"v": "x"})
            xd = comp_d[comp_d.target == "yoy"].set_index("quarter_end").v
        else:
            f = c[(c.family == s.family) & (c.variant == s.variant)]
            x = f[["entity", "quarter_end", "yoy_log"]].dropna().rename(columns={"yoy_log": "x"})
            xd = q[(q.family == s.family) & (q.variant == s.variant)].set_index("quarter_end").yoy_log.dropna()
        r = panel_test(horizon_rows(tgt, x)) or {"n_forecasts": 0, "passes": False}
        d = dbx_test(ydbx, xd) if r["passes"] else {}
        dbx_ok = bool(d.get("dbx_tests") and d["dbx_share_improved"] >= DBX_SHARE) if r["passes"] else None
        # Databricks check is reported for every family (indicative), but only counts for a comps pass
        d_all = d or dbx_test(ydbx, xd)
        out.append({"family": s.family, "variant": s.variant, "spec_source": s.source, **r, **d_all,
                    "passes_dbx": dbx_ok, "label": label(r["passes"], dbx_ok)})
    res = pd.DataFrame(out)
    res.to_csv(S3 / "hz_panel.csv", index=False)
    summary = {"tests": int((res.n_forecasts > 0).sum()), "comps_passes": int(res.passes.sum()),
               "medium_term_indicators": res[res.label.str.startswith("medium")].family.tolist(),
               "comps_only": res[res.label.str.startswith("4-quarter")].family.tolist()}
    (S3 / "hz_summary.json").write_text(json.dumps(summary, indent=2))
    print(res[["family", "variant", "n_forecasts", "ratio", "comps_better", "n_comps_tested", "passes",
               "dbx_tests", "dbx_share_improved", "label"]].round(3).to_string())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

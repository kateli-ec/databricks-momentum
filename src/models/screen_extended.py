"""Step 3d, extended protocol (research/step3_candidates.md section 10, written before this ran).

A. Two targets: YoY (as before) and QoQ (sequential) growth, relative to peers for share variants,
   own growth for absolute variants.
B. Panel forecast test on comps (primary): pooled rolling origin by calendar date across Snowflake,
   MongoDB, Datadog, Elastic, Confluent. Baseline y_it = a_i + b*y_i,t-1; candidate adds c*x_i,t-lead.
   Pass: pooled MAE <= 0.98 x baseline AND lower MAE in >= 60% of comps with test points.
   Frozen choice per family x kind x target: the passing (variant, lead) with the lowest MAE ratio.
C. Databricks confirmation: the frozen spec must lower MAE in >= 50% of the 4,000 draws.
D. Composite adoption index: members are each family's relative variant at its original stage-1
   lead; growth standardised per company with expanding mean/sd through the previous quarter
   (>= 8 quarters); index = mean of available members (>= 2). Tested as its own family.

Outputs: data/processed/step3/ext_panel.csv, ext_choice.csv, ext_dbx.csv, ext_composite_*.csv,
ext_summary.json

Usage: uv run python -m src.models.screen_extended
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, fiscal_quarter
from src.models.screen_features import LAST_TARGET, PEERS_FOR_DBX, _rolling_mae, is_relative

S3 = PROCESSED / "step3"
LEADS = (0, 1, 2)
RATIO, WIN_SHARE, DBX_SHARE, MIN_TRAIN_MONTHS = 0.98, 0.60, 0.50, 36
# Clarification added after the first run (2026-12-06): a "panel" needs at least 3 comps, as in the
# original stage-1 rule. Variants that exist only for Snowflake (SQL-peer and dbt shares) had passed
# with "1 of 1". This can only remove passes.
MIN_COMPS = 3
TARGETS = {"yoy": ("yoy_log", "rev_yoy_log", "rel_rev_yoy_log"), "qoq": ("qoq_log", "rev_qoq_log", "rel_rev_qoq_log")}
KEYS = ["family", "entity", "variant"]


def _shift_date(d: pd.Series, quarters: int) -> pd.Series:
    return (d + pd.DateOffset(months=3 * quarters)) + pd.offsets.MonthEnd(0)


def _prev_quarter(df: pd.DataFrame, col: str) -> pd.Series:
    """Value of `col` for the same entity one quarter earlier (matched by date, 80-100 days)."""
    p = df[["entity", "quarter_end", col]].drop_duplicates(["entity", "quarter_end"]).copy()
    p["quarter_end"] = _shift_date(p["quarter_end"], 1)
    m = df[["entity", "quarter_end"]].merge(p, on=["entity", "quarter_end"], how="left")
    return m[col].values


def panel_rows(c: pd.DataFrame, family: str, variant: str, lead: int, target: str) -> pd.DataFrame:
    fcol, own, rel = TARGETS[target]
    ycol = rel if is_relative(variant) else own
    f = c[(c.family == family) & (c.variant == variant)]
    x = f[["entity", "quarter_end", fcol]].dropna().rename(columns={fcol: "x"})
    x["quarter_end"] = _shift_date(x["quarter_end"], lead)
    tgt = c[["entity", "quarter_end", ycol]].drop_duplicates(["entity", "quarter_end"]).dropna().rename(columns={ycol: "y"})
    tgt["ylag"] = _prev_quarter(tgt, "y")
    return tgt.merge(x, on=["entity", "quarter_end"]).dropna()


def panel_test(rows: pd.DataFrame) -> dict | None:
    if rows.empty:
        return None
    rows = rows.sort_values("quarter_end")
    start = rows.quarter_end.min() + pd.DateOffset(months=MIN_TRAIN_MONTHS)
    ents = sorted(rows.entity.unique())
    errs = []
    for origin in sorted(rows.quarter_end.unique()):
        if origin < start:
            continue
        tr, te = rows[rows.quarter_end < origin], rows[rows.quarter_end == origin]
        te = te[te.entity.isin(tr.entity.unique())]
        if te.empty or len(tr) < 12:
            continue
        D = lambda d: np.column_stack([(np.asarray(d.entity, dtype=object)[:, None] == np.array(ents)[None, :]).astype(float), d.ylag.values])
        for cand in (False, True):
            Xtr, Xte = D(tr), D(te)
            if cand:
                Xtr, Xte = np.column_stack([Xtr, tr.x.values]), np.column_stack([Xte, te.x.values])
            beta = np.linalg.lstsq(Xtr, tr.y.values, rcond=None)[0]
            e = np.abs(te.y.values - Xte @ beta)
            for ent, err in zip(te.entity.values, e):
                errs.append({"origin": origin, "entity": ent, "cand": cand, "err": err})
    if not errs:
        return None
    E = pd.DataFrame(errs)
    by = E.pivot_table(index="entity", columns="cand", values="err", aggfunc="mean")
    base, cand = E[~E.cand].err.mean(), E[E.cand].err.mean()
    wins = int((by[True] < by[False]).sum())
    return {"n_forecasts": int((~E.cand).sum()), "n_comps_tested": int(len(by)), "mae_base_pp": 100 * base,
            "mae_signal_pp": 100 * cand, "ratio": cand / base, "comps_better": wins,
            "per_comp": "; ".join(f"{e} {100 * r[False]:.1f}->{100 * r[True]:.1f}" for e, r in by.iterrows()),
            "passes": bool(cand / base <= RATIO and wins / len(by) >= WIN_SHARE and len(by) >= MIN_COMPS)}


def composite(c: pd.DataFrame, dbxq: pd.DataFrame, members: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Equal-weight index of standardised member growth, for comps and for Databricks, per target."""
    def build(df):
        out = []
        for target, (fcol, _, _) in TARGETS.items():
            zs = []
            for m in members.itertuples():
                f = df[(df.family == m.family) & (df.variant == m.variant)][["entity", "quarter_end", fcol]].dropna()
                f["quarter_end"] = _shift_date(f["quarter_end"], int(m.lead))
                f = f.sort_values(["entity", "quarter_end"])
                g = f.groupby("entity")[fcol]
                mu = g.transform(lambda s: s.expanding(min_periods=8).mean().shift(1))
                sd = g.transform(lambda s: s.expanding(min_periods=8).std().shift(1))
                f["z"] = (f[fcol] - mu) / sd
                zs.append(f.dropna(subset=["z"])[["entity", "quarter_end", "z"]].assign(member=m.family))
            z = pd.concat(zs)
            idx = z.groupby(["entity", "quarter_end"]).agg(v=("z", "mean"), n=("z", "size")).reset_index()
            idx = idx[idx.n >= 2]
            out.append(idx.assign(target=target))
        return pd.concat(out)
    return build(c), build(dbxq)


def dbx_targets():
    """Relative and own YoY and QoQ draws at Databricks quarter ends (quarters x draws)."""
    d = np.load(PROCESSED / "step2" / "databricks_draws.npz")
    grid = pd.to_datetime(d["grid"])
    rr = pd.DataFrame(np.log(d["disclosed"]), index=grid)
    ends = [t for t in grid if t.month in (1, 4, 7, 10) and t <= LAST_TARGET]
    own = {"yoy": (rr - rr.shift(12)).loc[ends].dropna(), "qoq": (rr - rr.shift(3)).loc[ends].dropna()}
    rev = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    rev = rev[rev.ticker.isin(PEERS_FOR_DBX)].sort_values(["ticker", "end"])
    for k, n, days in (("yoy", 4, 365), ("qoq", 1, 91)):
        rev[k] = rev.groupby("ticker").revenue.transform(lambda s: np.log(s / s.shift(n)))
        lag = rev.groupby("ticker").end.shift(n)
        rev.loc[((rev.end - lag).dt.days - days).abs() > 20, k] = np.nan
    out = {}
    for k in ("yoy", "qoq"):
        peer = {}
        for t in own[k].index:
            near = rev[((rev.end - t).dt.days.abs() <= 45)].dropna(subset=[k])
            if near.ticker.nunique() == len(PEERS_FOR_DBX):
                peer[t] = near.groupby("ticker")[k].first().mean()
        peer = pd.Series(peer)
        o = own[k].loc[peer.index]
        out[k] = {"own": o, "rel": o.sub(peer, axis=0)}
    return out


def dbx_confirm(x: pd.Series, y_all: pd.DataFrame) -> dict:
    prev = {t: (t - pd.DateOffset(months=3)) + pd.offsets.MonthEnd(0) for t in y_all.index}
    idx = [t for t in y_all.index if t in x.index and prev[t] in y_all.index]
    if len(idx) <= 9:
        return {"dbx_tests": 0, "dbx_share_improved": np.nan, "dbx_mae_base_pp": np.nan, "dbx_mae_signal_pp": np.nan}
    yt, yl = y_all.loc[idx].values, y_all.loc[[prev[t] for t in idx]].values
    base, n = _rolling_mae(yt, yl, None)
    cand, _ = _rolling_mae(yt, yl, x.loc[idx].values)
    return {"dbx_tests": n, "dbx_share_improved": float(np.mean(cand < base)),
            "dbx_mae_base_pp": 100 * float(np.median(base)), "dbx_mae_signal_pp": 100 * float(np.median(cand))}


def main() -> None:
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    choice1 = pd.read_csv(S3 / "screen_stage1_choice.csv")
    members = choice1[choice1.kind == "relative"][["family", "variant", "lead"]]
    members = members[members.family != "pypi_dbt"]  # no comp analogue beyond Snowflake

    comp_c, comp_d = composite(c, q[q.entity == "DBX"], members)
    comp_c.to_csv(S3 / "ext_composite_comps.csv", index=False)
    comp_d.to_csv(S3 / "ext_composite_dbx.csv", index=False)

    # panel rows for every family x variant x lead x target, plus the composite
    res = []
    pairs = c[["family", "variant"]].drop_duplicates()
    pairs = pairs[pairs.family != "stackoverflow"]  # one comp only
    for target in TARGETS:
        for p in pairs.itertuples():
            for lead in LEADS:
                r = panel_test(panel_rows(c, p.family, p.variant, lead, target))
                if r:
                    res.append({"family": p.family, "variant": p.variant, "lead": lead, "target": target,
                                "kind": "relative" if is_relative(p.variant) else "absolute", **r})
        cc = comp_c[comp_c.target == target][["entity", "quarter_end", "v"]].rename(columns={"v": "x"})
        _, own, rel = TARGETS[target]
        tgt = c[["entity", "quarter_end", rel]].drop_duplicates(["entity", "quarter_end"]).dropna().rename(columns={rel: "y"})
        tgt["ylag"] = _prev_quarter(tgt, "y")
        r = panel_test(tgt.merge(cc, on=["entity", "quarter_end"]).dropna())
        if r:
            res.append({"family": "composite", "variant": "equal_weight_z", "lead": 0, "target": target, "kind": "relative", **r})
    panel = pd.DataFrame(res)
    panel.to_csv(S3 / "ext_panel.csv", index=False)

    choice = (panel[panel.passes].sort_values("ratio").groupby(["family", "kind", "target"]).head(1)
              .sort_values(["target", "family", "kind"]))
    choice.to_csv(S3 / "ext_choice.csv", index=False)

    # C. Databricks confirmation for each frozen choice
    T = dbx_targets()
    d = q[q.entity == "DBX"]
    rows = []
    for ch in choice.itertuples():
        y_all = T[ch.target]["rel" if ch.kind == "relative" else "own"]
        if ch.family == "composite":
            x = comp_d[comp_d.target == ch.target].set_index("quarter_end").v
        else:
            fcol = TARGETS[ch.target][0]
            f = d[(d.family == ch.family) & (d.variant == ch.variant)][["quarter_end", fcol]].dropna()
            f["quarter_end"] = _shift_date(f["quarter_end"], int(ch.lead))
            x = f.set_index("quarter_end")[fcol]
        hist = int(x[x.index <= LAST_TARGET].notna().sum())
        r = dbx_confirm(x, y_all)
        rows.append({"family": ch.family, "variant": ch.variant, "lead": ch.lead, "target": ch.target, "kind": ch.kind,
                     "panel_ratio": ch.ratio, "panel_comps_better": f"{ch.comps_better} of {ch.n_comps_tested}",
                     "history_quarters": hist, **r,
                     "passes_dbx": bool(r["dbx_tests"] and r["dbx_share_improved"] >= DBX_SHARE and hist >= 12)})
    dbx = pd.DataFrame(rows)
    dbx.to_csv(S3 / "ext_dbx.csv", index=False)
    summary = {"panel_tests": int(len(panel)), "panel_passes": int(panel.passes.sum()),
               "frozen_choices": int(len(choice)),
               "passing_all": [f"{r.family}/{r.variant}/lead{r.lead}/{r.target} ({r.kind})" for r in dbx[dbx.passes_dbx].itertuples()]}
    (S3 / "ext_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

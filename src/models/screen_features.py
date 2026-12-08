"""Step 3d: feature selection under the rules fixed in research/step3_candidates.md (section 5).

Structure (approved 2026-12-06): Databricks' growth = peer-group revenue growth (EDGAR, exact)
+ a relative term. Share-of-peer signals are therefore tested against *relative* revenue growth
(own YoY minus the peer average); absolute signals (share of the whole platform, of a reference
basket, of all Wikipedia views) are tested against own revenue growth, for comparison.

Stage 1 (comps, exact revenue): for each family x variant x lead (0, 1, 2 quarters), the
correlation between the signal's YoY log growth and the revenue target, comp by comp.
A (variant, lead) passes if at least 3 comps have >= 8 overlapping quarters and at least 75% of
them show the expected positive sign. Among passing pairs, the one with the highest pooled
within-comp correlation is chosen for the family and frozen.

Stage 2 (Databricks, rebuilt run-rate with 4,000 posterior draws): target y_t = YoY log growth
of the quarter-end run-rate minus the peer-average revenue YoY (Snowflake, MongoDB, Datadog,
Elastic). Rolling origin: fit on quarters before t, predict t; first fit uses 8 quarters.
Baseline y_t ~ 1 + y_{t-1}; candidate adds the frozen signal. A family passes if the candidate's
mean absolute error is lower in >= 70% of draws.

Outputs: data/processed/step3/screen_stage1.csv, screen_stage1_choice.csv, screen_stage2.csv,
screen_summary.json

Usage: uv run python -m src.models.screen_features
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, fiscal_quarter

S3 = PROCESSED / "step3"
PEERS_FOR_DBX = ["SNOW", "MDB", "DDOG", "ESTC"]  # fixed set; Confluent stopped filing in 2026
LEADS = (0, 1, 2)
MIN_N_COMP, MIN_COMPS, SIGN_SHARE = 8, 3, 0.75
MIN_TRAIN, PASS_SHARE, MIN_HISTORY = 8, 0.70, 12
LAST_TARGET = pd.Timestamp("2026-07-31")  # Q2 FY27: last quarter anchored by a disclosure
RELATIVE_PREFIXES = ("share_peers", "share_sqlpeers", "share_peermed")


def is_relative(variant: str) -> bool:
    return variant.startswith(RELATIVE_PREFIXES)


def _lagged(df: pd.DataFrame, lead: int, keys: list[str]) -> pd.DataFrame:
    """Signal from `lead` quarters earlier, matched by date (comps' quarter ends can be any month)."""
    x = df[keys + ["quarter_end", "yoy_log"]].dropna().copy()
    x["quarter_end"] = (x["quarter_end"] + pd.DateOffset(months=3 * lead)) + pd.offsets.MonthEnd(0)
    return x.rename(columns={"yoy_log": "x"})


def stage1() -> tuple[pd.DataFrame, pd.DataFrame]:
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    keys = ["family", "entity", "variant"]
    tgt = c[keys + ["quarter_end", "rev_yoy_log", "rel_rev_yoy_log"]]
    rows = []
    for lead in LEADS:
        m = _lagged(c, lead, keys).merge(tgt, on=keys + ["quarter_end"])
        m["y"] = np.where(m.variant.map(is_relative), m.rel_rev_yoy_log, m.rev_yoy_log)
        m = m.dropna(subset=["x", "y"])
        for (fam, var), g in m.groupby(["family", "variant"]):
            per = []
            for ent, h in g.groupby("entity"):
                if len(h) >= MIN_N_COMP and h.x.std() > 0 and h.y.std() > 0:
                    per.append((ent, len(h), np.corrcoef(h.x, h.y)[0, 1]))
            if not per:
                continue
            ok = [p for p in per]
            gd = g[g.entity.isin([p[0] for p in ok])].copy()
            gd["xd"] = gd.x - gd.groupby("entity").x.transform("mean")
            gd["yd"] = gd.y - gd.groupby("entity").y.transform("mean")
            pooled = np.corrcoef(gd.xd, gd.yd)[0, 1] if len(gd) > 2 else np.nan
            n_pos = sum(r > 0 for _, _, r in ok)
            rows.append({
                "family": fam, "variant": var, "lead": lead,
                "target": "relative revenue YoY" if is_relative(var) else "own revenue YoY",
                "n_comps": len(ok), "n_positive": n_pos, "pooled_within_r": pooled,
                "n_obs": len(gd),
                "per_comp": "; ".join(f"{e} r={r:+.2f} (n={n})" for e, n, r in ok),
                "passes": len(ok) >= MIN_COMPS and n_pos / len(ok) >= SIGN_SHARE,
            })
    s1 = pd.DataFrame(rows).sort_values(["family", "variant", "lead"])
    s1["kind"] = np.where(s1.variant.map(is_relative), "relative", "absolute")
    # one frozen choice per family and kind (relative share vs absolute level)
    choice = (s1[s1.passes].sort_values("pooled_within_r", ascending=False)
              .groupby(["family", "kind"]).head(1).sort_values(["family", "kind"]))
    return s1, choice


def dbx_target() -> pd.DataFrame:
    """Draws of Databricks' relative YoY at fiscal quarter ends: quarters x draws."""
    d = np.load(PROCESSED / "step2" / "databricks_draws.npz")
    grid = pd.to_datetime(d["grid"])
    rr = pd.DataFrame(np.log(d["disclosed"]), index=grid)
    yoy = rr - rr.shift(12)
    ends = [t for t in grid if t.month in (1, 4, 7, 10) and t <= LAST_TARGET]
    yoy = yoy.loc[ends].dropna()

    rev = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    rev = rev[rev.ticker.isin(PEERS_FOR_DBX)].sort_values(["ticker", "end"])
    rev["g"] = rev.groupby("ticker").revenue.transform(lambda s: np.log(s / s.shift(4)))
    lag_end = rev.groupby("ticker").end.shift(4)
    rev.loc[((rev.end - lag_end).dt.days - 365).abs() > 20, "g"] = np.nan
    peer = {}
    for t in yoy.index:
        near = rev[((rev.end - t).dt.days.abs() <= 45)].dropna(subset=["g"])
        if near.ticker.nunique() == len(PEERS_FOR_DBX):  # all four peers, so the mix never changes
            peer[t] = near.groupby("ticker").g.first().mean()
    peer = pd.Series(peer)
    yoy = yoy.loc[peer.index]
    return yoy.sub(peer, axis=0), yoy, peer


def _rolling_mae(yt: np.ndarray, ylag: np.ndarray, X_fixed: np.ndarray | None) -> np.ndarray:
    """yt, ylag: (n, S) draws of y_t and y_{t-1} (taken from the gap-free target series).
    Model y_t ~ 1 + y_{t-1} [+ X_fixed_t]. Returns MAE per draw over rolling origins."""
    n, S = yt.shape
    errs = []
    for k in range(MIN_TRAIN, n):
        cols = [np.ones((k, S)), ylag[:k]]
        cols_new = [np.ones(S), ylag[k]]
        if X_fixed is not None:
            xf = X_fixed
            cols.append(np.repeat(xf[:k, None], S, axis=1))
            cols_new.append(np.repeat(xf[k], S))
        X = np.stack(cols, axis=-1).transpose(1, 0, 2)  # S, k, p
        Y = yt[:k].T[..., None]  # S, k, 1
        XtX = X.transpose(0, 2, 1) @ X + 1e-9 * np.eye(X.shape[-1])
        beta = np.linalg.solve(XtX, X.transpose(0, 2, 1) @ Y)[..., 0]  # S, p
        pred = (beta * np.stack(cols_new, axis=-1)).sum(axis=1)
        errs.append(np.abs(yt[k] - pred))
    return np.mean(errs, axis=0), len(errs)


def stage2(choice: pd.DataFrame) -> pd.DataFrame:
    rel, own, peer = dbx_target()
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    q = q[q.entity == "DBX"]
    rows = []
    for _, ch in choice.iterrows():
        target = rel if is_relative(ch.variant) else own
        f = q[(q.family == ch.family) & (q.variant == ch.variant)]
        hist = int(f[f.quarter_end <= LAST_TARGET].yoy_log.notna().sum())
        x = _lagged(f.assign(family=ch.family), int(ch.lead), ["family"]).set_index("quarter_end").x
        prev = {t: (t - pd.DateOffset(months=3)) + pd.offsets.MonthEnd(0) for t in target.index}
        idx = [t for t in target.index if t in x.index and prev[t] in target.index]
        yt = target.loc[idx].values
        ylag = target.loc[[prev[t] for t in idx]].values
        r = {"family": ch.family, "variant": ch.variant, "lead": int(ch.lead),
             "target": "relative YoY" if is_relative(ch.variant) else "own YoY",
             "history_quarters": hist, "overlap_quarters": len(idx),
             "first": fiscal_quarter(idx[0]) if idx else None, "last": fiscal_quarter(idx[-1]) if idx else None}
        if len(idx) > MIN_TRAIN + 1:
            base, n_test = _rolling_mae(yt, ylag, None)
            cand, _ = _rolling_mae(yt, ylag, x.loc[idx].values)
            r.update({"n_test": n_test, "mae_base_pp": 100 * np.median(base), "mae_signal_pp": 100 * np.median(cand),
                      "share_draws_improved": float(np.mean(cand < base))})
        else:
            r.update({"n_test": 0, "mae_base_pp": np.nan, "mae_signal_pp": np.nan, "share_draws_improved": np.nan})
        r["passes_history"] = hist >= MIN_HISTORY
        r["passes_fit"] = bool(r["share_draws_improved"] >= PASS_SHARE) if r["n_test"] else False
        rows.append(r)
    s2 = pd.DataFrame(rows)
    # Rule 5: redundancy among families that pass both
    keep = s2[s2.passes_history & s2.passes_fit]
    red = []
    for i, a in keep.iterrows():
        for j, b in keep.iterrows():
            if j <= i:
                continue
            xa = q[(q.family == a.family) & (q.variant == a.variant)].set_index("quarter_end").yoy_log
            xb = q[(q.family == b.family) & (q.variant == b.variant)].set_index("quarter_end").yoy_log
            both = pd.concat([xa, xb], axis=1, sort=True).dropna()
            if len(both) >= 8 and abs(both.corr().iloc[0, 1]) > 0.8:
                red.append((a.family, b.family, both.corr().iloc[0, 1]))
    s2["redundant_with"] = s2.family.map({a: f"{b} (r={r:.2f})" for a, b, r in red} | {b: f"{a} (r={r:.2f})" for a, b, r in red})
    return s2, rel, own, peer


def main() -> None:
    s1, choice = stage1()
    s1.to_csv(S3 / "screen_stage1.csv", index=False)
    choice.to_csv(S3 / "screen_stage1_choice.csv", index=False)
    s2, rel, own, peer = stage2(choice)
    s2.to_csv(S3 / "screen_stage2.csv", index=False)
    # Diagnostic only (not used for selection): stage 2 for every variant and lead on Databricks,
    # to show whether the stage-2 result depends on the stage-1 choice.
    allpairs = s1[["family", "variant", "lead"]].drop_duplicates()
    diag, *_ = stage2(allpairs)
    diag.to_csv(S3 / "screen_stage2_diagnostic_all_variants.csv", index=False)
    pd.DataFrame({"quarter_end": rel.index, "fiscal_quarter": [fiscal_quarter(t) for t in rel.index],
                  "dbx_yoy_log_p50": own.median(axis=1).values, "peer_rev_yoy_log": peer.values,
                  "rel_yoy_log_p10": rel.quantile(0.1, axis=1).values, "rel_yoy_log_p50": rel.median(axis=1).values,
                  "rel_yoy_log_p90": rel.quantile(0.9, axis=1).values}).to_csv(S3 / "dbx_relative_target.csv", index=False)
    summary = {"families_tested_stage1": int(s1.family.nunique()), "pairs_tested_stage1": int(len(s1)),
               "families_passing_stage1": int(choice.family.nunique()),
               "passing_all": [f"{r.family}/{r.variant}/lead{r.lead} ({r.target})"
                               for r in s2[s2.passes_history & s2.passes_fit].itertuples()]}
    (S3 / "screen_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

"""Step 4c: Tranco website rank through the registered forecast tests (research/step4c_probes.md).

Signal, as registered: the relative log rank s = -(log rank - mean log rank of the six domains), on
the list for each company's own quarter ends, so a higher value means relatively more traffic.
Growth: YoY (s_t - s_t-4q) and QoQ (s_t - s_t-1q). Scope agreed 2026-12-06: leads 0 and 1.

Tests (unchanged code from src/models/screen_extended.py):
- Test 5, comps panel: pooled MAE <= 0.98 x baseline and better at >= 60% of >= 3 comps.
- Test 6, Databricks confirmation (only for a test-5 pass): lower MAE in >= 50% of 4,000 draws,
  with >= 12 quarters of history.
- Sign check (diagnostic, as in src/site/export_step4b.signcheck) for every specification.

Outputs: data/processed/step4/tranco_features_comps.csv, tranco_features_dbx.csv, tranco_tests.csv,
tranco_summary.json

Usage: uv run python -m src.models.screen_tranco
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED
from src.models.screen_extended import TARGETS, _shift_date, dbx_confirm, dbx_targets, panel_rows, panel_test
from src.models.screen_features import LAST_TARGET
from src.site.export_step4b import _fit

S3, S4 = PROCESSED / "step3", PROCESSED / "step4"
FAMILY, VARIANT = "tranco", "share_peers_logrank"
LEADS = (0, 1)


def relative_rank() -> pd.DataFrame:
    r = pd.read_csv(S4 / "tranco_ranks.csv", parse_dates=["quarter_end"])
    p = r.pivot(index="quarter_end", columns="entity", values="rank").dropna()
    lr = np.log(p)
    s = -(lr.sub(lr.mean(axis=1), axis=0))
    return s.stack().rename("value").reset_index()


def growth(s: pd.DataFrame) -> pd.DataFrame:
    out = s.copy()
    for col, q in (("yoy_log", 4), ("qoq_log", 1)):
        prev = s.copy()
        prev["quarter_end"] = _shift_date(prev["quarter_end"], q)
        out = out.merge(prev.rename(columns={"value": col + "_prev"}), on=["entity", "quarter_end"], how="left")
        out[col] = out["value"] - out[col + "_prev"]
        out = out.drop(columns=col + "_prev")
    return out.assign(family=FAMILY, variant=VARIANT)


def main() -> None:
    comps = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    rev_cols = ["revenue", "rev_yoy_log", "rev_qoq_log", "peer_rev_yoy_log", "peer_rev_qoq_log", "n_peers", "rel_rev_yoy_log", "rel_rev_qoq_log"]
    targets = comps[["entity", "quarter_end"] + rev_cols].drop_duplicates(["entity", "quarter_end"])
    g = growth(relative_rank())
    c = targets.merge(g, on=["entity", "quarter_end"], how="inner")  # each comp's own quarter ends only
    d = g[(g.entity == "DBX") & g.quarter_end.dt.month.isin([1, 4, 7, 10])]
    c.to_csv(S4 / "tranco_features_comps.csv", index=False)
    d.to_csv(S4 / "tranco_features_dbx.csv", index=False)

    T = dbx_targets()
    rows = []
    for target in TARGETS:
        fcol = TARGETS[target][0]
        for lead in LEADS:
            pr = panel_rows(c, FAMILY, VARIANT, lead, target)
            res = panel_test(pr) or {}
            # sign check: comps pooled with company intercepts, and per Databricks draw
            D = pd.get_dummies(pr.entity).astype(float).values
            cc = float(_fit(np.c_[D, pr.ylag, pr.x], pr.y)[-1]) if len(pr) else np.nan
            x = d.set_index("quarter_end")[fcol].dropna()
            x.index = _shift_date(pd.Series(x.index), lead).values
            y = T[target]["rel"]
            prev = lambda t: (t - pd.DateOffset(months=3)) + pd.offsets.MonthEnd(0)
            idx = [t for t in x.index if t in y.index and prev(t) in y.index]
            share = None
            if len(idx) >= 8:
                xv, yt, yl = x.loc[idx].values, y.loc[idx].values, y.loc[[prev(t) for t in idx]].values
                coefs = [_fit(np.c_[np.ones(len(xv)), yl[:, k], xv], yt[:, k])[-1] for k in range(yt.shape[1])]
                share = 100 * float(np.mean(np.array(coefs) > 0))
            row = {"target": target, "lead": lead, "panel_rows": len(pr), **res,
                   "comps_coef_sign": "+" if cc > 0 else "−", "dbx_pairs": len(idx), "dbx_expected_sign_pct": share}
            if res.get("passes"):
                hist = int(x[x.index <= LAST_TARGET].notna().sum())
                conf = dbx_confirm(x, y)
                row.update({"history_quarters": hist, **conf,
                            "passes_dbx": bool(conf["dbx_tests"] and conf["dbx_share_improved"] >= 0.5 and hist >= 12)})
            rows.append(row)
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items() if k != "per_comp"}, flush=True)
            print("   per comp (baseline -> with signal, MAE pp):", res.get("per_comp"), flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(S4 / "tranco_tests.csv", index=False)
    summary = {"panel_tests": int(len(t)), "panel_passes": int(t.get("passes", pd.Series(dtype=bool)).fillna(False).sum()),
               "dbx_passes": int(t.get("passes_dbx", pd.Series(dtype=bool)).fillna(False).sum()) if "passes_dbx" in t else 0}
    (S4 / "tranco_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

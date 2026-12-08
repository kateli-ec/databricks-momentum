"""Step 4 of the revised plan: which signals were most predictive (design: research/rebuild_log.md, step 4).

A. Ranked signal table from the registered test outputs of Steps 3, 3b and 4c plus the sign check.
B. Signal-augmented variant of the base case C2 on the Databricks backtest, scored with Diebold-Mariano.

Outputs: data/processed/step4/signal_ranking.csv, signal_augmented.csv, signal_augmented_summary.json

Usage: uv run python -m src.models.signal_rank
"""
import json

import numpy as np
import pandas as pd

from src.models import direction_contest as C
from src.models import forecast as F
from src.models import phase0_tests as P0
from src.models.screen_extended import panel_rows

P = F.PROCESSED
S3, S3B, S4 = P / "step3", P / "step3b", P / "step4"
SITE = P.parents[1] / "site" / "step4_data"

NAMES = {"pypi_client": "PyPI client-library share", "npm": "npm SQL client share", "pypi_desktop": "PyPI desktop installs share",
         "wikipedia": "Wikipedia page views share", "trends": "Google Trends share", "hn_mentions": "Hacker News mentions share",
         "hn_hiring": "Hacker News job posts share", "sec_mentions": "SEC filing mentions share", "pypi_basket": "PyPI package baskets share",
         "github_repos": "GitHub new repositories share", "composite": "Equal-weight composite of signals",
         "cust_sec": "SEC filings: companies naming a relationship", "cust_hn": "HN job posts: active employers",
         "cust_stories": "Customer stories published", "cust_fed": "Federal agencies with awards", "tranco": "Website traffic rank (Tranco)"}


def ranking() -> pd.DataFrame:
    s2 = pd.read_csv(S3 / "screen_stage2.csv")
    ext = pd.read_csv(S3 / "ext_panel.csv")
    ch = pd.read_csv(S3 / "ext_dbx.csv")
    hz = pd.read_csv(S3 / "hz_panel.csv")
    cp = pd.read_csv(S3B / "validate_4b_panel.csv")
    cd = pd.read_csv(S3B / "validate_4b_dbx.csv")
    ch_ = pd.read_csv(S3B / "validate_4b_horizon.csv")
    tr = pd.read_csv(S4 / "tranco_tests.csv")
    sg = {r["id"]: r for r in json.loads((SITE / "cx_signcheck.json").read_text())["rows"]}
    rows = []
    for fam in NAMES:
        r = {"id": fam, "signal": NAMES[fam]}
        a = s2[(s2.family == fam) & (s2.target == "relative YoY")]
        r["dbx_1q_share_improved_pct"] = 100 * a.share_draws_improved.max() if len(a) else np.nan
        pass_s2 = bool((s2[s2.family == fam].share_draws_improved >= 0.70).any())
        panel = pd.concat([ext[ext.family == fam], cp[cp.family == fam]])
        if fam == "tranco":
            panel = tr
        r["comps_panel_best_ratio"] = panel.ratio.min() if len(panel) else np.nan
        pass_panel = bool(panel.passes.astype(str).eq("True").any()) if len(panel) else False
        conf = pd.concat([ch[ch.family == fam].rename(columns={"dbx_share_improved": "s"}), cd[cd.family == fam].rename(columns={"dbx_share_improved": "s"})])
        if len(conf):
            r["dbx_1q_share_improved_pct"] = np.nanmax([r["dbx_1q_share_improved_pct"], 100 * conf.s.max()])
        pass_conf = bool(conf.passes_dbx.astype(str).eq("True").any()) if len(conf) else False
        h = pd.concat([hz[hz.family == fam], ch_[ch_.family == fam]])
        r["comps_4q_ratio"] = h.ratio.min() if len(h) else np.nan
        pass_hz = bool(h.passes.astype(str).eq("True").any()) if len(h) else False
        r["registered_pass"] = pass_s2 or (pass_panel and pass_conf) or pass_hz
        r["passes_where"] = "; ".join(k for k, v in (("one-quarter Databricks test", pass_s2), ("comps panel + Databricks confirmation", pass_panel and pass_conf),
                                                      ("four-quarter comps test", pass_hz)) if v)
        sc = sg.get(fam)
        r["sign_check"] = sc["verdict"] if sc else "not checked"
        good = sc is not None and sc["verdict"] == "Expected sign on comps and Databricks"
        bad = sc is not None and not good
        if r["registered_pass"] and good:
            r["tier"], r["tier_label"] = 1, "Predictive"
        elif r["registered_pass"]:
            r["tier"], r["tier_label"] = 2, "Passes a test with the wrong sign (treated as chance)" if bad else "Passes a test; sign not checked"
        elif good:
            r["tier"], r["tier_label"] = 3, "Tracks the story, not predictive"
        else:
            r["tier"], r["tier_label"] = 4, "Not predictive"
        rows.append(r)
    d = pd.DataFrame(rows)
    d = d.sort_values(["tier", "dbx_1q_share_improved_pct"], ascending=[True, False], na_position="last").reset_index(drop=True)
    d.insert(0, "rank", range(1, len(d) + 1))
    return d


SPEC = {"cust_sec": ("c", "share_peers_active", 2), "github_repos": ("f", "share_peers", 1), "cust_stories": ("c", "share_peers_new", 0)}


def augmented(tier: pd.Series) -> tuple[pd.DataFrame, dict]:
    comps = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    dbxf = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    cust = pd.read_csv(S3B / "customer_features.csv", parse_dates=["quarter_end"])
    targets = comps[["entity", "quarter_end", "rel_rev_yoy_log", "rel_rev_qoq_log", "rev_yoy_log", "rev_qoq_log"]].drop_duplicates(["entity", "quarter_end"])
    cust_c = cust[cust.entity.isin(targets.entity.unique())].merge(targets, on=["entity", "quarter_end"], how="left")
    d = C.panel()
    _, pairs = C.refclass_cases(d)
    _, allm, _ = C.peer_series(d)
    dc = C.dbx(pairs, allm)
    rows, summ = [], {}
    for fam, (src, var, lead) in SPEC.items():
        if fam not in tier.index or tier[fam] not in (1, 3):
            continue
        base = comps if src == "f" else cust_c
        pr = panel_rows(base, fam, var, lead, "yoy")
        ents = sorted(pr.entity.unique())
        xs = (dbxf if src == "f" else cust)
        xs = xs[(xs.family == fam) & (xs.variant == var) & (xs.entity == "DBX")].set_index("quarter_end").yoy_log.dropna()
        for h in F.HORIZONS:
            cs = sorted([c for c in dc if c["h"] == h], key=lambda c: c["origin"])
            keep = []
            for c in cs:
                t, tt = c["origin"], c["target"]
                xd = F.shift(tt, -lead)
                tr = pr[pr.quarter_end <= t]
                past = xs[xs.index <= t]
                if xd not in xs.index or len(tr) < 12 or len(past) < 4:
                    continue
                X = np.column_stack([(np.asarray(tr.entity, dtype=object)[:, None] == np.array(ents, dtype=object)[None, :]).astype(float), tr.ylag.values, tr.x.values])
                beta = float(np.linalg.lstsq(X, tr.y.values, rcond=None)[0][-1])
                adj = beta * (xs[xd] - past.mean())
                keep.append((c, adj, beta))
            if len(keep) < 6:
                continue
            A = np.array([c["actual"] for c, _, _ in keep])
            Ec2 = A - np.array([c["C2"] for c, _, _ in keep])
            Ev = A - np.array([c["C2"] + adj for c, adj, _ in keep])
            Dm = 100 * (np.abs(Ec2) - np.abs(Ev))
            res = np.array([P0.dm(Dm[:, j], h) for j in range(Dm.shape[1])])
            md = Dm.mean(axis=0)
            jm = int(np.argsort(md)[len(md) // 2])
            improved = float(np.mean(np.abs(Ev).mean(axis=0) < np.abs(Ec2).mean(axis=0)))
            r = {"id": f"{fam}-h{h}", "signal": NAMES[fam], "tier": int(tier[fam]), "h": h, "lead": lead, "origins": len(keep),
                 "mae_c2_pp": 100 * float(np.median(np.abs(Ec2).mean(axis=0))), "mae_variant_pp": 100 * float(np.median(np.abs(Ev).mean(axis=0))),
                 "share_draws_improved_pct": 100 * improved, "dm_stat": float(res[jm, 0]), "dm_p": float(res[jm, 1]),
                 "beta_last": keep[-1][2], "adj_last_pp": 100 * keep[-1][1]}
            r["replaces_c2"] = bool(h == 1 and r["dm_p"] < 0.05 and r["mae_variant_pp"] < r["mae_c2_pp"] and improved >= 0.70)
            rows.append(r)
    out = pd.DataFrame(rows)
    summ["any_variant_replaces_c2"] = bool(out.replaces_c2.any()) if len(out) else False
    return out, summ


def main() -> None:
    rk = ranking()
    rk.to_csv(S4 / "signal_ranking.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 250)
    print(rk[["rank", "signal", "tier_label", "comps_panel_best_ratio", "dbx_1q_share_improved_pct", "comps_4q_ratio", "passes_where", "sign_check"]].round(3).to_string())
    aug, summ = augmented(rk.set_index("id").tier)
    aug.to_csv(S4 / "signal_augmented.csv", index=False, float_format="%.4f")
    summ["ranking_tiers"] = rk.groupby("tier_label").size().to_dict()
    (S4 / "signal_augmented_summary.json").write_text(json.dumps(summ, indent=2))
    print(aug.round(3).to_string())
    print(summ)


if __name__ == "__main__":
    main()

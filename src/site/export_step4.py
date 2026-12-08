"""Export Step 4 (signals tab) datasets: JSON {rows, meta}, where meta carries the code that made
the rows (read from disk) and the input files, as in export_step2.

Every number comes from data/processed/step3/; the words that describe each signal (what it
measures, its caveat) are written here once and cite research/step3_*.md.

Usage: uv run python -m src.site.export_step4      -> site/step4_data/*.json
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, ROOT
from src.site.review_step3 import left_out, platforms, q_order

S3 = PROCESSED / "step3"
OUT = ROOT / "site" / "step4_data"
CODE = {
    "export": ROOT / "src/site/export_step4.py",
    "features": ROOT / "src/features/build_features.py",
    "screen": ROOT / "src/models/screen_features.py",
    "extended": ROOT / "src/models/screen_extended.py",
    "horizon": ROOT / "src/models/screen_horizon.py",
}
START = pd.Timestamp("2019-01-01")

# (id, family, variant, unit, tier, signal name, what it measures, caveat)
SIGNALS = [
    ("npm", "npm", "share_peers", "pct", "model", "npm SQL client share",
     "Downloads of @databricks/sql as a share of seven data-platform npm packages",
     "History starts in 2022, so the evidence rests on few points"),
    ("pypi", "pypi_client", "share_peers_pip", "pct", "model", "PyPI client-library share (pip)",
     "pip downloads of databricks-sql-connector as a share of seven data-platform client libraries",
     "Helps on Databricks (72% of draws) but not confirmed by the comps panel"),
    ("desktop", "pypi_desktop", "share_peers", "pct", "medium", "PyPI desktop installs share",
     "Windows and macOS downloads of the seven client libraries: human developers rather than CI servers",
     "4-quarter pass rests on 3 of 5 comps; the Databricks check has one test point"),
    ("dbt", "pypi_dbt", "share_peers_pip", "pct", "core", "dbt adapter share (pip)",
     "dbt-databricks as a share of the Databricks, Snowflake and BigQuery dbt adapters",
     "Only Snowflake has a public-company dbt adapter, so it cannot be tested as a predictor"),
    ("sec", "sec_mentions", "share_peers", "pct", "core", "SEC filing mentions share",
     "Distinct companies naming the platform in SEC filings over the trailing 12 months, share of four platforms",
     "A mention is not a purchase; 'Snowflake' also matches unrelated uses"),
    ("github", "github_repos", "share_peers", "pct", "core", "GitHub new-repository share",
     "Public repositories created each quarter that mention the platform, share of seven",
     "Every platform's count jumped in 2025-26, most likely AI-generated repositories; shares cancel the common part"),
    ("hn", "hn_mentions", "share_peers", "pct", "core", "Hacker News mentions share",
     "Stories and comments naming each company, share of seven",
     "Mindshare among developers; Snowflake mentions need a data-platform context word"),
    ("hnjobs", "hn_hiring", "share_peers", "pct", "context", "Hacker News job posts share",
     "Posts in the monthly 'Who is hiring' threads that name each company's products, share of seven",
     "About 20 Databricks posts a year, so quarters are noisy"),
    ("wiki", "wikipedia", "share_peermed", "x", "context", "Wikipedia views vs median peer",
     "Views of the Databricks article divided by the median of the seven company articles",
     "Datadog's article had automated traffic in 2025; English Wikipedia views are falling overall"),
    ("trends", "trends", "share_peers", "pct", "context", "Google Trends share",
     "Search interest in the Databricks topic, share of seven company topics",
     "Every topic falls after Aug 2026, so Q3 FY27 is flagged"),
]
TIER = {"model": (1, "Monitor only: passed one-quarter tests, but with the opposite sign"), "medium": (2, "Monitor only: passed the 4-quarter test, but with the opposite sign"),
        "core": (3, "Core exhibit: tracked, not predictive"), "context": (4, "Context, with caveats")}


def meta(codes, inputs):
    m = [{"label": CODE[c].name, "value": CODE[c].read_text(), "type": "code", "lang": "python"} for c in codes]
    m += [{"label": "Input", "value": i} for i in inputs]
    m.append({"label": "Repository", "value": "github.com/kateli-ec/databricks-altdata (private)"})
    return m


def clean(v):
    if isinstance(v, (float, np.floating)):
        return None if not np.isfinite(v) else round(float(v), 4)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def write(name, rows, codes, inputs):
    rows = [{k: clean(v) for k, v in r.items()} for r in rows]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta(codes, inputs)}, ensure_ascii=False))
    print(name, len(rows))


def series():
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    rows = []
    for sid, fam, var, unit, *_ in SIGNALS:
        f = q[(q.family == fam) & (q.variant == var) & (q.quarter_end >= START)]
        for r in f.itertuples():
            rows.append({"signal": sid, "entity": r.entity, "fiscal_quarter": r.fiscal_quarter,
                         "quarter_end": r.quarter_end.strftime("%Y-%m-%d"),
                         "value": 100 * r.value if unit == "pct" else r.value, "unit": unit})
    rows.sort(key=lambda r: (r["signal"], r["entity"], r["quarter_end"]))
    return rows


def scorecard():
    s2 = pd.read_csv(S3 / "screen_stage2.csv")
    s1c = pd.read_csv(S3 / "screen_stage1_choice.csv")
    p = pd.read_csv(S3 / "ext_panel.csv")
    d = pd.read_csv(S3 / "ext_dbx.csv")
    hz = pd.read_csv(S3 / "hz_panel.csv").set_index("family")
    rows = []
    for sid, fam, var, unit, tier, name, what, caveat in SIGNALS:
        rel = s2[(s2.family == fam) & s2.variant.str.startswith(("share_peers", "share_sqlpeers", "share_peermed"))]
        g = p[(p.family == fam) & (p.kind == "relative") & (p.n_comps_tested >= 3)]
        best = {t: g[g.target == t].sort_values("ratio").head(1) for t in ("yoy", "qoq")}
        conf = d[(d.family == fam) & (d.kind == "relative") & d.passes_dbx.astype(bool)]
        h = hz.loc[fam] if fam in hz.index and hz.loc[fam].n_forecasts > 0 else None
        if conf.shape[0]:
            label = "Passes the extended protocol (" + {"qoq": "QoQ", "yoy": "YoY"}[conf.target.iloc[0]] + ")"
        elif len(rel) and bool(rel.passes_fit.iloc[0]) and bool(rel.passes_history.iloc[0]):
            label = "Passes the original protocol (YoY)"
        elif h is not None and h.passes:
            label = "Passes the 4-quarter test on comps"
        elif fam == "pypi_dbt":
            label = "Untestable: one public comp"
        else:
            label = "Fails every forecast test"
        rows.append({
            "id": sid, "signal": name, "tier": TIER[tier][1], "tier_order": TIER[tier][0], "measures": what,
            "stage1_frozen": bool((s1c.family == fam).any()),
            "orig_draws_improved_pct": 100 * rel.share_draws_improved.iloc[0] if len(rel) else None,
            "orig_test_quarters": int(rel.n_test.iloc[0]) if len(rel) else None,
            "ext_ratio_yoy": best["yoy"].ratio.iloc[0] if len(best["yoy"]) else None,
            "ext_ratio_qoq": best["qoq"].ratio.iloc[0] if len(best["qoq"]) else None,
            "ext_dbx_draws_improved_pct": 100 * conf.dbx_share_improved.iloc[0] if len(conf) else None,
            "hz_ratio": h.ratio if h is not None else None,
            "hz_comps_better": f"{int(h.comps_better)} of {int(h.n_comps_tested)}" if h is not None else None,
            "result": label, "caveat": caveat,
        })
    return rows


def evidence():
    """Headline evidence for the three signals with a role in step 5."""
    s2 = pd.read_csv(S3 / "screen_stage2.csv")
    sel = s2[(s2.family == "pypi_client") & (s2.variant == "share_peers_pip")].iloc[0]
    d = pd.read_csv(S3 / "ext_dbx.csv")
    n = d[d.passes_dbx.astype(bool)].iloc[0]
    p = pd.read_csv(S3 / "ext_panel.csv")
    nb = p[(p.family == n.family) & (p.variant == n.variant) & (p.lead == n.lead) & (p.target == n.target) & (p.kind == n.kind)].iloc[0]
    pp = p[(p.family == "pypi_client") & (p.variant == "share_peers_pip") & (p.lead == 0) & (p.kind == "relative")].set_index("target")
    hz = pd.read_csv(S3 / "hz_panel.csv").set_index("family").loc["pypi_desktop"]
    return [
        {"id": "npm", "protocol": "Extended (QoQ)", "comps_ratio": nb.ratio, "comps_forecasts": int(nb.n_forecasts),
         "comps_better": f"{int(nb.comps_better)} of {int(nb.n_comps_tested)}", "dbx_draws_improved_pct": 100 * n.dbx_share_improved,
         "dbx_mae_base_pp": n.dbx_mae_base_pp, "dbx_mae_signal_pp": n.dbx_mae_signal_pp, "dbx_test_quarters": int(n.dbx_tests)},
        {"id": "pypi", "protocol": "Original (YoY)", "comps_ratio": pp.loc["yoy", "ratio"], "comps_forecasts": int(pp.loc["yoy", "n_forecasts"]),
         "comps_better": f"{int(pp.loc['yoy', 'comps_better'])} of {int(pp.loc['yoy', 'n_comps_tested'])}",
         "dbx_draws_improved_pct": 100 * sel.share_draws_improved, "dbx_mae_base_pp": sel.mae_base_pp,
         "dbx_mae_signal_pp": sel.mae_signal_pp, "dbx_test_quarters": int(sel.n_test)},
        {"id": "desktop", "protocol": "4-quarter test", "comps_ratio": hz.ratio, "comps_forecasts": int(hz.n_forecasts),
         "comps_better": f"{int(hz.comps_better)} of {int(hz.n_comps_tested)}", "dbx_draws_improved_pct": 100 * hz.dbx_share_improved,
         "dbx_mae_base_pp": hz.dbx_mae_base_pp, "dbx_mae_signal_pp": hz.dbx_mae_signal_pp, "dbx_test_quarters": int(hz.dbx_tests)},
    ]


def tests():
    s1 = pd.read_csv(S3 / "screen_stage1.csv")
    s2 = pd.read_csv(S3 / "screen_stage2.csv")
    dg = pd.read_csv(S3 / "screen_stage2_diagnostic_all_variants.csv")
    p = pd.read_csv(S3 / "ext_panel.csv")
    d = pd.read_csv(S3 / "ext_dbx.csv")
    hz = pd.read_csv(S3 / "hz_panel.csv")
    hz = hz[hz.n_forecasts > 0]
    return [
        {"stage": "Original stage 1: comps, direction of the relationship", "tests": len(s1), "passes": int(s1.passes.sum()), "used_to_choose": True},
        {"stage": "Original stage 2: Databricks, 70% of draws", "tests": len(s2), "passes": int((s2.passes_fit & s2.passes_history).sum()), "used_to_choose": True},
        {"stage": "Original stage 2, every variant (diagnostic only)", "tests": len(dg), "passes": None, "used_to_choose": False},
        {"stage": "Extended: comps panel forecast test", "tests": len(p), "passes": int(p.passes.sum()), "used_to_choose": True},
        {"stage": "Extended: Databricks confirmation, 50% of draws", "tests": len(d), "passes": int(d.passes_dbx.astype(bool).sum()), "used_to_choose": True},
        {"stage": "4-quarter-ahead test: comps", "tests": len(hz), "passes": int(hz.passes.sum()), "used_to_choose": True},
    ] + tests_3b()


def tests_3b():
    """Step 3b customer-group tests (research/step3b_customer_plan.md, Part 4)."""
    b = PROCESSED / "step3b"
    if not (b / "validate_4a.csv").exists():
        return []
    a = pd.read_csv(b / "validate_4a.csv")
    p = pd.read_csv(b / "validate_4b_panel.csv")
    d = pd.read_csv(b / "validate_4b_dbx.csv")
    h = pd.read_csv(b / "validate_4b_horizon.csv")
    h = h[h.n_forecasts > 0]
    g = pd.read_csv(b / "diag_sec_no_invest.csv")
    return [
        {"stage": "Customer groups: does each customer-group signal track the peers' customer metrics", "tests": len(a), "passes": int(a.passes.sum()), "used_to_choose": True},
        {"stage": "Customer groups: comps panel forecast test", "tests": len(p), "passes": int(p.passes.sum()), "used_to_choose": True},
        {"stage": "Customer groups: Databricks confirmation, 50% of draws", "tests": len(d), "passes": int(d.passes_dbx.astype(bool).sum()), "used_to_choose": True},
        {"stage": "Customer groups: 4-quarter-ahead test", "tests": len(h), "passes": int(h.passes.sum()), "used_to_choose": True},
        {"stage": "Customer groups: SEC without investment mentions (diagnostic only)", "tests": int((g.test == "panel").sum()), "passes": int(g[g.test == "panel"].passes.sum()), "used_to_choose": False},
    ]


def target():
    t = pd.read_csv(S3 / "dbx_relative_target.csv")
    return [{"fiscal_quarter": r.fiscal_quarter, "quarter_end": r.quarter_end,
             "dbx_yoy_pct": 100 * (np.exp(r.dbx_yoy_log_p50) - 1), "peer_yoy_pct": 100 * (np.exp(r.peer_rev_yoy_log) - 1),
             "gap_p10": 100 * r.rel_yoy_log_p10, "gap_p50": 100 * r.rel_yoy_log_p50, "gap_p90": 100 * r.rel_yoy_log_p90}
            for r in t.itertuples()]


def roles():
    g = pd.read_csv(S3 / "greenhouse_roles_by_function_region.csv")
    g = g[g.board == "databricks"].fillna({"region": "Unspecified"})
    snap = pd.read_csv(S3 / "greenhouse_jobs_snapshot.csv", usecols=["board", "snapshot_retrieved_at"])
    at = snap[snap.board == "databricks"].snapshot_retrieved_at.iloc[0][:10]
    names = {"go_to_market": "Go-to-market", "r_and_d": "R&D", "g_and_a": "G&A", "other": "Other"}
    return [{"id": f"{r.function}-{r.region}", "function": names.get(r.function, r.function), "region": r.region,
             "open_roles": int(r.open_roles), "snapshot": at} for r in g.itertuples()]


def fed():
    u = pd.read_csv(S3 / "usaspending_quarterly.csv")
    u = u[u.level == "prime"]
    return [{"fiscal_quarter": r.fiscal_quarter, "quarter_end": r.quarter_end, "n_awards": int(r.n_awards),
             "amount_usd": float(r.amount_usd)} for r in u.itertuples()]


def plat():
    return [{"year": r["y"], "pypi_downloads": r["py"], "pypi_partial_year": bool(r.get("py_partial")),
             "so_questions": r["so"], "wiki_monthly_views": r["wk"]} for r in platforms()]


def main():
    write("sig_series", series(), ["export", "features"], ["data/processed/step3/features_quarterly_dbx.csv"])
    write("sig_scorecard", scorecard(), ["export", "screen", "extended", "horizon"],
          ["data/processed/step3/screen_stage2.csv", "ext_panel.csv", "ext_dbx.csv", "hz_panel.csv"])
    write("sig_evidence", evidence(), ["export", "screen", "extended", "horizon"],
          ["data/processed/step3/screen_stage2.csv", "ext_panel.csv", "ext_dbx.csv", "hz_panel.csv"])
    write("sig_tests", tests(), ["export"], ["data/processed/step3/screen_stage1.csv, screen_stage2.csv, ext_panel.csv, ext_dbx.csv, hz_panel.csv"])
    write("sig_target", target(), ["export", "screen"], ["data/processed/step3/dbx_relative_target.csv"])
    write("sig_roles", roles(), ["export"], ["data/processed/step3/greenhouse_roles_by_function_region.csv (Greenhouse job board API snapshot)"])
    write("sig_fed", fed(), ["export"], ["data/processed/step3/usaspending_quarterly.csv (USAspending.gov API)"])
    write("sig_platform", plat(), ["export"], ["data/processed/step3/pypi_total_monthly.csv, stackexchange_quarterly.csv, wikipedia_monthly.csv"])
    lo = left_out()
    write("sig_leftout", [{"idea": r["idea"], "tells": r["tells"], "paid_only": r["paid"], "reason": r["why"].replace("`", "")} for r in lo],
          ["export"], ["research/step3_candidates.md, section 4"])


if __name__ == "__main__":
    main()

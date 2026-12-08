"""Export the Step 4 close-out datasets for the analyst dashboard (tab 3).

- cx_sigrev / cx_sigrev_r: each tested signal's growth against revenue growth relative to peers, per
  company-quarter, at the tested specification (variant, target, lead), with correlations.
- cx_osplit: Linux versus laptop (Windows, macOS) downloads of matched customer tooling, Databricks
  and its two closest peers.
- cx_mix: Databricks package downloads by product line (AI, SQL and BI, platform tooling).
- cx_gtm: open roles by function, share of all open roles (one snapshot).
- cx_tests: the signal tests, each with its rule and how many tests and passes it produced.
- cx_paid: paid datasets ranked by the question each would settle.
- cx_findings: what we know, how sure we are, and where it goes in the deck and investor dashboard.

Every number comes from data/processed/; the words are written here.
Usage: uv run python -m src.site.export_step4b
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, fiscal_quarter, fiscal_quarter_end
from src.models.screen_extended import dbx_targets, panel_rows
from src.site import export_step4 as e4

S3, S3B, S4 = PROCESSED / "step3", PROCESSED / "step3b", PROCESSED / "step4"
ENT = {"DBX": "Databricks", "SNOW": "Snowflake", "MDB": "MongoDB", "DDOG": "Datadog", "ESTC": "Elastic", "CFLT": "Confluent", "BQ": "BigQuery"}

# family, source table, variant, target, lead, label, section
SPECS = [
    ("npm", "f", "share_peers", "qoq", 0, "npm SQL client share", "3d"),
    ("pypi_client", "f", "share_peers_pip", "yoy", 0, "PyPI client-library share (pip)", "3d"),
    ("pypi_desktop", "f", "share_peers", "yoy", 4, "PyPI desktop installs share, 4 quarters ahead", "3e"),
    ("cust_sec", "c", "share_peers_active", "yoy", 2, "SEC filings: active companies naming a relationship", "3e"),
    ("cust_hn", "c", "share_peers_active", "yoy", 0, "HN job posts: active employers", "3e"),
    ("cust_stories", "c", "share_peers_new", "yoy", 0, "Customer stories: newly published", "3e"),
    ("github_repos", "f", "share_peers", "yoy", 1, "GitHub new repositories share", "3f"),
    ("hn_mentions", "f", "share_peers", "yoy", 2, "Hacker News mentions share", "3f"),
]


def _r(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1]) if len(a) >= 6 and a.std() > 0 and b.std() > 0 else None


def sigrev():
    comps = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    dbxf = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    cust = pd.read_csv(S3B / "customer_features.csv", parse_dates=["quarter_end"])
    tgt_cols = ["entity", "quarter_end", "rel_rev_yoy_log", "rel_rev_qoq_log", "rev_yoy_log", "rev_qoq_log"]
    targets = comps[tgt_cols].drop_duplicates(["entity", "quarter_end"])
    cust_c = cust[cust.entity.isin(targets.entity.unique())].merge(targets, on=["entity", "quarter_end"], how="left")
    T = dbx_targets()
    rows, stats = [], []
    for fam, src, var, target, lead, label, sec in SPECS:
        base = comps if src == "f" else cust_c
        pr = panel_rows(base, fam, var, lead, target)
        for r in pr.itertuples():
            rows.append({"family": fam, "entity": r.entity, "quarter_end": f"{r.quarter_end:%Y-%m-%d}", "x": 100 * r.x, "y": 100 * r.y,
                         "y_p10": None, "y_p90": None})
        # Databricks: the signal's growth at quarter t, against the rebuilt relative growth at t + lead
        d = (dbxf if src == "f" else cust)
        d = d[(d.family == fam) & (d.variant == var) & (d.entity == "DBX")][["quarter_end", f"{target}_log"]].dropna()
        y = T[target]["rel"]
        for q in d.itertuples():
            t = (q.quarter_end + pd.DateOffset(months=3 * lead)) + pd.offsets.MonthEnd(0)
            if t in y.index:
                v = y.loc[t].values
                rows.append({"family": fam, "entity": "DBX", "quarter_end": f"{t:%Y-%m-%d}", "x": 100 * getattr(q, f"{target}_log"),
                             "y": 100 * float(np.median(v)), "y_p10": 100 * float(np.quantile(v, 0.1)), "y_p90": 100 * float(np.quantile(v, 0.9))})
        fr = pd.DataFrame([r for r in rows if r["family"] == fam])
        comp_part = fr[fr.entity != "DBX"]
        for e, g in fr.groupby("entity"):
            stats.append({"id": f"{fam}-{e}", "family": fam, "entity": e, "company": ENT[e], "n": len(g), "r": _r(g.x, g.y)})
        stats.append({"id": f"{fam}-COMPS", "family": fam, "entity": "COMPS", "company": "Comps pooled", "n": len(comp_part), "r": _r(comp_part.x, comp_part.y)})
        stats.append({"id": f"{fam}-SPEC", "family": fam, "entity": "SPEC", "company": label, "n": None, "r": None,
                      "target": target.upper(), "lead": lead, "variant": var, "section": sec})
    out = []
    for i, r in enumerate(rows):
        r["id"] = f"{r['family']}-{r['entity']}-{r['quarter_end']}"
        r["fiscal_quarter"] = fiscal_quarter(pd.Timestamp(r["quarter_end"]))
        out.append(r)
    return out, stats


def _fit(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def signcheck():
    """Sign of the signal's coefficient in the tested model, fitted on all data: comps (company
    intercepts + last value + signal) and Databricks (per draw). Expected sign is positive for every
    signal: a rising share of peers should mean faster growth relative to peers. Not a registered test;
    a check on how the registered passes arise."""
    from src.models.screen_horizon import horizon_rows
    comps = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    dbxf = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    cust = pd.read_csv(S3B / "customer_features.csv", parse_dates=["quarter_end"])
    targets = comps[["entity", "quarter_end", "rel_rev_yoy_log", "rel_rev_qoq_log", "rev_yoy_log", "rev_qoq_log"]].drop_duplicates(["entity", "quarter_end"])
    cust_c = cust[cust.entity.isin(targets.entity.unique())].merge(targets, on=["entity", "quarter_end"], how="left")
    T = dbx_targets()
    out = []
    for fam, src, var, target, lead, label, sec in SPECS:
        base = comps if src == "f" else cust_c
        if lead == 4:  # the four-quarter test: y at t+4 on y at t and x at t
            tg = base[["entity", "quarter_end", "rel_rev_yoy_log"]].drop_duplicates(["entity", "quarter_end"]).dropna().rename(columns={"rel_rev_yoy_log": "y"})
            xx = base[(base.family == fam) & (base.variant == var)][["entity", "quarter_end", "yoy_log"]].dropna().rename(columns={"yoy_log": "x"})
            r = horizon_rows(tg, xx)
        else:
            r = panel_rows(base, fam, var, lead, target)
        D = pd.get_dummies(r.entity).astype(float).values
        cc = float(_fit(np.c_[D, r.ylag, r.x], r.y)[-1])
        d = (dbxf if src == "f" else cust)
        x = d[(d.family == fam) & (d.variant == var) & (d.entity == "DBX")].set_index("quarter_end")[f"{target}_log"].dropna()
        y = T[target]["rel"]
        sh = lambda t, k: (t + pd.DateOffset(months=3 * k)) + pd.offsets.MonthEnd(0)
        if lead == 4:
            pairs = [(t, sh(t, 4), t) for t in x.index if sh(t, 4) in y.index and t in y.index]
        else:
            pairs = [(t, sh(t, lead), sh(sh(t, lead), -1)) for t in x.index if sh(t, lead) in y.index and sh(sh(t, lead), -1) in y.index]
        share = None
        if len(pairs) >= 8:
            xv = np.array([x.loc[a] for a, _, _ in pairs]); yt = y.loc[[b for _, b, _ in pairs]].values; yl = y.loc[[c for _, _, c in pairs]].values
            coefs = [_fit(np.c_[np.ones(len(xv)), yl[:, s], xv], yt[:, s])[-1] for s in range(yt.shape[1])]
            share = 100 * float(np.mean(np.array(coefs) > 0))
        verdict = ("Expected sign on comps and Databricks" if cc > 0 and share is not None and share >= 50 else
                   "Expected sign on comps; opposite on Databricks" if cc > 0 and share is not None else
                   "Opposite sign on comps" if cc <= 0 else "Expected sign on comps; too few Databricks points")
        out.append({"id": fam, "signal": label, "target": {"yoy": "YoY", "qoq": "QoQ"}[target], "lead": lead, "comps_coef_sign": "+" if cc > 0 else "−",
                    "comps_n": len(r), "dbx_pairs": len(pairs), "dbx_expected_sign_pct": share, "verdict": verdict})
    return out


MATCHED = {"DBX": ["databricks-sql-connector", "dbt-databricks"], "SNOW": ["snowflake-connector-python", "dbt-snowflake"],
           "BQ": ["google-cloud-bigquery", "dbt-bigquery"]}


def _quarter(df):
    df = df[~df.partial_month].copy()
    df["qe"] = df.month.map(fiscal_quarter_end)
    n = df.groupby("qe").month.nunique()
    return df[df.qe.isin(n[n == 3].index)]


def osplit():
    s = pd.read_csv(S4 / "pypi_system_monthly.csv", parse_dates=["month"])
    s = s[s.apply(lambda r: r.project in MATCHED[r.entity], axis=1) & s.system_group.isin(["Linux", "Desktop"])]
    q = _quarter(s).groupby(["qe", "system_group", "entity"]).downloads.sum().unstack("entity").dropna()
    out = []
    for (qe, sg), r in q.iterrows():
        tot = r.sum()
        for e in MATCHED:
            prev = q.loc[(qe - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0), sg][e] if ((qe - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0), sg) in q.index else None
            out.append({"id": f"{qe:%Y-%m-%d}-{sg}-{e}", "quarter_end": f"{qe:%Y-%m-%d}", "fiscal_quarter": fiscal_quarter(qe), "system": sg,
                        "entity": e, "downloads": int(r[e]), "share_pct": 100 * r[e] / tot,
                        "yoy_pct": None if prev is None or not prev else 100 * (r[e] / prev - 1)})
    return [o for o in out if o["quarter_end"] >= "2022-01-31"]


MIX = {"AI": ["databricks-agents", "databricks-vectorsearch", "databricks-langchain", "databricks-ai-bridge", "databricks-openai", "databricks-mcp"],
       "SQL and BI": ["databricks-sql-connector", "databricks-sqlalchemy", "dbt-databricks"],
       "Platform tooling": ["databricks-sdk", "databricks-cli", "databricks-connect"]}
MIX_BASE = "2025-01-31"


def mix():
    p = pd.read_csv(S3 / "pypi_monthly.csv", parse_dates=["month"])
    p = p[(p.installer_group == "pip")]
    lk = {pkg: g for g, ps in MIX.items() for pkg in ps}
    p = p[p.project.isin(lk)]
    p["line"] = p.project.map(lk)
    q = _quarter(p).groupby(["qe", "line"]).downloads.sum().unstack("line")
    q = q[q.index >= "2023-01-31"]
    share = q.div(q.sum(axis=1), axis=0) * 100
    base = q.loc[pd.Timestamp(MIX_BASE)]
    out = []
    for qe, r in q.iterrows():
        for line in MIX:
            v = r.get(line)
            if pd.isna(v) or not v:
                continue
            prev_t = (qe - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0)
            prev = q[line].get(prev_t) if prev_t in q.index else None
            out.append({"id": f"{qe:%Y-%m-%d}-{line}", "quarter_end": f"{qe:%Y-%m-%d}", "fiscal_quarter": fiscal_quarter(qe), "line": line,
                        "downloads": int(v), "index": 100 * v / base[line], "share_pct": float(share.loc[qe, line]),
                        "yoy_pct": None if prev is None or pd.isna(prev) or not prev else 100 * (v / prev - 1)})
    return out


def gtm():
    g = pd.read_csv(S3 / "greenhouse_roles_by_function_region.csv")
    g = g[g.board == "databricks"].groupby("function").open_roles.sum()
    names = {"go_to_market": "Go-to-market (sales, field, marketing)", "r_and_d": "Research and development", "g_and_a": "General and administrative", "other": "Other"}
    return [{"id": f, "function": names.get(f, f), "open_roles": int(v), "share_pct": 100 * v / g.sum()} for f, v in g.sort_values(ascending=False).items()]


def tests():
    t = {r["stage"]: r for r in json.loads((e4.OUT / "sig_tests.json").read_text())["rows"]}

    def tp(*stages):
        rs = [t[s] for s in stages]
        return sum(r["tests"] for r in rs), sum(r["passes"] or 0 for r in rs)

    spec = [
        ("1. A causal story", "Before any data is compared: what part of the business the signal stands for, which way it should move, and how far it should lead.",
         "Written down for all 33 ideas in research/step3_candidates.md; ideas without a story were not tested.", None),
        ("2. Enough history", "At least 12 fiscal quarters after cleaning, so a backtest has enough forecast origins.",
         "Short-history signals (databricks-sqlalchemy, Asset Bundles, AI packages) are shown but not tested.", None),
        ("3. Direction on comps (original, stage 1)", "Signal growth moves the expected way with revenue growth at 4 of 5 comps (3 of 4 where a comp has no analogue). Picks one transform and lead per signal, then freezes them.",
         "A screen, not a selection: it only checks the sign.", ("Original stage 1: comps, direction of the relationship",)),
        ("4. Databricks forecast (original, stage 2)", "Adding the frozen signal to last quarter's growth lowers the out-of-sample error of a rolling one-quarter forecast of Databricks' relative YoY growth in at least 70% of the 4,000 rebuilt-revenue draws.",
         "Scored on only 8 to 13 estimated Databricks quarters.", ("Original stage 2: Databricks, 70% of draws",)),
        ("5. Comps panel forecast (extended)", "Pooled across five comps with exact revenue, the signal cuts one-quarter-ahead forecast error to 0.98x the baseline or less, and helps at 60% or more of at least 3 comps. YoY and QoQ targets, leads 0 to 2.",
         "The main evidence: about 80 to 100 forecasts against exact revenue.", ("Extended: comps panel forecast test",)),
        ("6. Databricks confirmation (extended)", "The comps winner must not hurt on Databricks: lower error in at least 50% of the 4,000 draws.",
         "Only confirms; the panel test carries the evidence.", ("Extended: Databricks confirmation, 50% of draws",)),
        ("7. Four quarters ahead", "The same panel rule on a target one year out: does today's signal growth improve a forecast of relative growth four quarters later, beyond today's growth?",
         "The only test at the year-ahead horizon.", ("4-quarter-ahead test: comps",)),
        ("8. Customer-metric check (company groups)", "For company groups only: rank correlation of at least 0.3 with the comps' disclosed customer growth or retention, positive at 3 or more comps, on non-overlapping fiscal years.",
         "Checks that a group measures customers before asking whether it helps the forecast.", ("Customer groups: does each customer-group signal track the peers' customer metrics",)),
        ("9. Company groups under tests 5 to 7", "The same panel, Databricks and four-quarter rules, applied to the company-group signals.",
         "SEC passes as registered but not without investment mentions; stories fail on Databricks.",
         ("Customer groups: comps panel forecast test", "Customer groups: Databricks confirmation, 50% of draws", "Customer groups: 4-quarter-ahead test")),
    ]
    out = []
    for i, (name, rule, note, stages) in enumerate(spec):
        n, p = tp(*stages) if stages else (None, None)
        out.append({"id": f"t{i}", "test": name, "rule": rule, "note": note, "tests": n, "passes": p})
    return out


PAID = [
    (1, "Cloud marketplace and compute spend panels", "How fast Databricks consumption is growing month by month between disclosures, and in which cloud",
     "Measures billing directly; would replace download proxies for the nowcast"),
    (2, "Credit-card and invoice transaction panels", "Spend per paying account, and whether growth comes from existing accounts or new ones",
     "Settles the growth split that disclosures only bound (retention above 140%)"),
    (3, "Technographics (which companies run Databricks)", "New-customer counts by company size and wins against Snowflake",
     "The acquisition driver, which free data tracks only through proxies"),
    (4, "Third-party job-post panels with history", "Demand for Databricks skills across all employers, not just HN posters",
     "Tests the acquisition signal on a far larger sample"),
    (5, "Secondary-market share prices", "What private investors are paying, as a check on implied growth expectations",
     "Context for valuation, not for the ARR forecast"),
]


def paid():
    return [{"id": f"p{p}", "priority": p, "dataset": d, "question": q, "why": w} for p, d, q, w in PAID]


def findings():
    dec = {r["id"]: r for r in json.loads((e4.OUT / "cx_decomp.json").read_text())["rows"]}
    lg = {r["entity"]: r for r in json.loads((e4.OUT / "cx_large.json").read_text())["rows"]}
    ev = {r["id"]: r for r in json.loads((e4.OUT / "sig_evidence.json").read_text())["rows"]}
    tt = json.loads((e4.OUT / "sig_tests.json").read_text())["rows"]
    used = sum(r["tests"] for r in tt if r["used_to_choose"])
    tranco = len(pd.read_csv(PROCESSED / "step4/tranco_tests.csv"))
    s5 = json.loads((PROCESSED / "step5/summary.json").read_text())
    sa = pd.read_csv(PROCESSED / "step4/signal_augmented.csv").set_index("id").loc["cust_sec-h1"]
    fin, reg = s5["forecast_final"], s5["forecast_registered"]
    ff = lambda d, k: f"${d[k]['rr_p50'] / 1000:.2f}B (+{d[k]['yoy_pct_p50']:.0f}%)"
    j = dec["DBX-2026-01-31"]
    F = [
        ("Growth", "Databricks' growth has accelerated and is company-specific: from above 50% to about 80% YoY by July 2026, about twice the growth of Snowflake, the only peer at its scale.",
         "High", "Company disclosures; rebuilt run-rate (tab 2); peer filings", "Slides 1-2; Momentum page"),
        ("Drivers", f"Existing customers drive most of the growth: at least {j['existing_pts']:.0f} of {j['growth_pct']:.0f} points in January 2026, and $1M+ customers grew {lg['DBX']['large_growth_pct']:.0f}% in the year to July 2026 (Snowflake {lg['SNOW']['large_growth_pct']:.0f}%).",
         "Medium: retention is a floor, so the split is a bound", "3a", "Slide 3"),
        ("Cost", "The growth is not bought with unusual cost: twice Snowflake's growth at its scale, with positive free cash flow and a gross margin inside the peer range.",
         "Medium: Databricks' margins come from press reports", "3b", "Slide 3 (one line); appendix"),
        ("Signals", "Client-library and pipeline downloads are 97-99% Linux (servers and pipelines), so they sit closer to paid, running workloads than attention signals do. None of them adds to a forecast with the expected sign.",
         "Medium", "3c, 3d", "Slide 4; Adoption page"),
        ("Signals", f"Two expansion signals pass the registered rules at the margin: npm share (QoQ, {ev['npm']['dbx_draws_improved_pct']:.0f}% of Databricks draws) and PyPI client share (YoY, {ev['pypi']['dbx_draws_improved_pct']:.0f}%), and desktop installs pass the four-quarter test on comps. All three help only with the opposite sign to their causal story, so they are left out of the forecast and kept as monitors (decided 2026-12-06).",
         "High that they should not drive the forecast", "3d, 3e, 3g", "Slide 5; Forecast page"),
        ("Signals", f"Free data adds little beyond revenue momentum: {used + tranco} tests used to choose ({used} signal tests, plus {tranco} for website rank), and a handful of passes near the bar. Only one signal predicts with the expected sign: the number of companies naming a Databricks relationship in SEC filings. Added to the base case it cuts the Databricks error from {sa.mae_c2_pp:.2f} to {sa.mae_variant_pp:.2f} points, too little to rule out luck (p = {sa.dm_p:.2f}), so it is a monitor; its current reading would add about +{sa.adj_last_pp:.1f} points of growth. Momentum and disclosures tell us how much; the alternative data tells us why and where, and warns us if it changes.",
         "High", "3g; 3h archive", "Slide 5; core message"),
        ("Forecast", f"Base case (median of six simple models): growth cools slightly from 83%. Run-rate {ff(fin, 'Q3 FY27')} at Oct 31 2026 and {ff(fin, 'Q4 FY27')} at Jan 31 2027 (80% ranges ${fin['Q3 FY27']['rr_p10'] / 1000:.2f}-{fin['Q3 FY27']['rr_p90'] / 1000:.2f}B and ${fin['Q4 FY27']['rr_p10'] / 1000:.2f}-{fin['Q4 FY27']['rr_p90'] / 1000:.2f}B). Downside if the lead over peers fades at the comps' pace: {ff(reg, 'Q3 FY27')} and {ff(reg, 'Q4 FY27')}.",
         "Medium: the base case beat growth holds on 36 listed software companies (one quarter ahead, p = 0.0025) and tied it on Databricks' own history", "research/step5_results.md; research/rebuild_log.md", "Slides 1, 7; Forecast page"),
        ("Product mix", "AI packages are growing fastest from a small base (under a tenth of Databricks package downloads); disclosed run-rates (warehousing above $1.5B, AI above $1.4B in January 2026 and reported at $1.7B in June 2026, Lakebase above $100M) are the anchor, the packages only a proxy.",
         "Medium: packages are a proxy for use", "3d product mix; tab 1", "Slides 3, 6; Product mix page"),
        ("Competition", "Databricks has taken share from Snowflake and BigQuery in connectors and dbt adapters since 2022; the latest quarter is biased down by the August 2026 break in PyPI data.",
         "Medium", "3d; 3f", "Slide 6; Competition page"),
        ("Watch", "A slowdown would show first as existing customers optimising spend; watch any retention disclosure below 140% and the early-warning statuses.",
         "Medium", "3f", "Slide 8; Momentum scorecard"),
        ("Limits", "Few Databricks data points, figures that are floors, downloads as proxies, relationships borrowed from comps, and Free Edition noise since June 2025.",
         "-", "Start here (weak points); 3h", "Slide 9"),
    ]
    return [{"id": f"f{i}", "topic": a, "finding": b, "confidence": c, "evidence": d, "goes_to": e} for i, (a, b, c, d, e) in enumerate(F)]


def main():
    w = e4.write
    e4.CODE["export4b"] = e4.ROOT / "src/site/export_step4b.py"
    rows, stats = sigrev()
    w("cx_sigrev", rows, ["export4b"], ["data/processed/step3/features_quarterly_comps.csv, features_quarterly_dbx.csv; step3b/customer_features.csv; step2/databricks_draws.npz"])
    w("cx_sigrev_r", stats, ["export4b"], ["computed from cx_sigrev"])
    w("cx_signcheck", signcheck(), ["export4b"], ["data/processed/step3/features_quarterly_comps.csv, features_quarterly_dbx.csv; step3b/customer_features.csv; step2/databricks_draws.npz"])
    w("cx_osplit", osplit(), ["export4b"], ["data/processed/step4/pypi_system_monthly.csv (public PyPI ClickHouse, by operating system)"])
    w("cx_mix", mix(), ["export4b"], ["data/processed/step3/pypi_monthly.csv (pip installs)"])
    w("cx_gtm", gtm(), ["export4b"], ["data/processed/step3/greenhouse_roles_by_function_region.csv"])
    w("cx_tests", tests(), ["export4b"], ["research/step3_candidates.md; site/step4_data/sig_tests.json"])
    w("cx_paid", paid(), ["export4b"], ["research/step3_candidates.md section 8; research/step4_closeout.md"])
    w("cx_findings", findings(), ["export4b"], ["site/step4_data/cx_decomp.json, cx_large.json, sig_evidence.json, sig_tests.json; data/processed/step4/tranco_tests.csv; data/processed/step5/summary.json"])


if __name__ == "__main__":
    main()

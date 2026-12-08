"""Export Step 3b (growth drivers, customer groups, cost structure) datasets for dashboard Tab 3.

JSON {rows, meta} in site/step4_data/, alongside the Step 4 signal datasets, using the same writer.
Every number comes from data/processed/step3b/ (or step3 for the target); the words that describe
each driver and archived item are written here once and cite research/step3b_*.md.

Usage: uv run python -m src.site.export_step3b
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, ROOT, fiscal_quarter
from src.site import export_step4 as e4

S3B = PROCESSED / "step3b"
e4.CODE.update({
    "export3b": ROOT / "src/site/export_step3b.py",
    "decomp": ROOT / "src/models/customer_decomp.py",
    "costs": ROOT / "src/models/peer_costs.py",
    "validate": ROOT / "src/models/customer_validate.py",
    "kpis": ROOT / "src/collectors/peer_kpis.py",
    "secrel": ROOT / "src/features/sec_relationships.py",
    "groups": ROOT / "src/features/customer_groups.py",
    "diag": ROOT / "src/models/customer_validate_diag.py",
    "stories": ROOT / "src/collectors/customer_stories.py",
    "bundles": ROOT / "src/collectors/github_bundles.py",
})
NAME = {"DBX": "Databricks", "SNOW": "Snowflake", "MDB": "MongoDB", "DDOG": "Datadog", "ESTC": "Elastic", "CFLT": "Confluent"}
PEER_QUARTER = lambda d: pd.Timestamp(d).strftime("%b %Y")


def decomp():
    d = pd.read_csv(S3B / "decomp.csv", parse_dates=["period_end"])
    # one NRR statement per date: keep the tighter (exact before floor) where two exist
    d["o"] = d.nrr_bound.map({"exact": 0, "approx": 1, "floor": 2, "ceiling": 3})
    d = d.sort_values(["entity", "period_end", "o"]).drop_duplicates(["entity", "period_end"])
    rows = []
    for r in d.itertuples():
        rows.append({"id": f"{r.entity}-{r.period_end:%Y-%m-%d}", "entity": r.entity, "company": NAME[r.entity],
                     "period_end": f"{r.period_end:%Y-%m-%d}", "label": PEER_QUARTER(r.period_end),
                     "growth_pct": 100 * r.growth_p50, "growth_p10_pct": 100 * r.growth_p10, "growth_p90_pct": 100 * r.growth_p90,
                     "nrr_pct": r.nrr, "nrr_bound": r.nrr_bound, "existing_pts": 100 * r.existing_part, "existing_bound": r.existing_bound,
                     "new_pts": 100 * r.new_part_p50, "new_bound": r.new_bound, "new_share_pct": 100 * r.new_share_of_growth_p50})
    return rows


def decomp_summary():
    d = pd.read_csv(S3B / "decomp.csv", parse_dates=["period_end"])
    d = d[d.period_end >= "2024-01-01"]
    out = []
    for e, g in d.groupby("entity"):
        exact = (g.nrr_bound.isin(["exact", "approx"])).mean()
        out.append({"entity": e, "company": NAME[e], "quarters": len(g), "growth_pct": 100 * g.growth_p50.median(),
                    "existing_pts": 100 * g.existing_part.median(), "new_pts": 100 * g.new_part_p50.median(),
                    "new_share_pct": 100 * g.new_share_of_growth_p50.median(),
                    "nrr_basis": "exact or approximate" if exact >= 0.5 else "mostly bounds (floor or ceiling)"})
    return sorted(out, key=lambda r: (r["entity"] != "DBX", -r["growth_pct"]))


def customers():
    k = pd.read_csv(S3B / "peer_kpis_quarterly.csv", parse_dates=["period_end"])
    rows = [{"id": f"{r.ticker}-{r.period_end:%Y-%m-%d}", "entity": r.ticker, "company": NAME[r.ticker],
             "period_end": f"{r.period_end:%Y-%m-%d}", "customers_total": r.customers_total, "customers_large": r.customers_large,
             "large_threshold": r.large_threshold, "nrr_pct": r.nrr_value, "nrr_bound": r.nrr_bound, "nrr_wording": r.nrr_bound_detail}
            for r in k.itertuples()]
    dc = pd.read_csv(S3B / "dbx_customers.csv", parse_dates=["period_end"])
    for r in dc.itertuples():
        rows.append({"id": f"DBX-{r.metric}-{r.period_end:%Y-%m-%d}-{int(r.value)}", "entity": "DBX", "company": "Databricks",
                     "period_end": f"{r.period_end:%Y-%m-%d}", "metric": r.metric, "value": r.value, "bound": r.bound,
                     "source_url": r.source_url})
    return rows


def large_growth():
    """Latest year-on-year change in large customers and total customers, peers and Databricks."""
    k = pd.read_csv(S3B / "peer_kpis_quarterly.csv", parse_dates=["period_end"]).sort_values(["ticker", "period_end"])
    rev = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    out = []
    for t, g in k.groupby("ticker"):
        g = g.set_index("period_end")
        d = g.index.max()
        p = [x for x in g.index if abs((x - (d - pd.DateOffset(years=1))).days) < 10]
        if not p:
            continue
        p = p[0]
        rv = rev[(rev.ticker == t) & ((rev.end - d).dt.days.abs() <= 10)]
        out.append({"entity": t, "company": NAME[t], "period": PEER_QUARTER(d), "large_threshold": g.large_threshold[d],
                    "large_then": g.customers_large[p], "large_now": g.customers_large[d],
                    "large_growth_pct": 100 * (g.customers_large[d] / g.customers_large[p] - 1),
                    "total_growth_pct": 100 * (g.customers_total[d] / g.customers_total[p] - 1) if pd.notna(g.customers_total[d]) and pd.notna(g.customers_total[p]) else None,
                    "revenue_growth_pct": float(rv.yoy_pct.iloc[0]) if len(rv) and pd.notna(rv.yoy_pct.iloc[0]) else None,
                    "basis": "exact counts from 10-Q/10-K"})
    dc = pd.read_csv(S3B / "dbx_customers.csv", parse_dates=["period_end"])
    m1 = dc[dc.metric == "customers_over_1m"].set_index("period_end").value
    tot = dc[(dc.metric == "customers_total") & (dc.bound == "floor")].groupby("period_end").value.max()
    yoy, _ = __import__("src.models.customer_decomp", fromlist=["dbx_growth"]).dbx_growth()
    now, then = pd.Timestamp("2026-07-31"), pd.Timestamp("2025-07-31")
    out.insert(0, {"entity": "DBX", "company": "Databricks", "period": PEER_QUARTER(now), "large_threshold": "$1M+ (company wording: customers above $1M run-rate)",
                   "large_then": m1.get(then), "large_now": m1.get(now), "large_growth_pct": 100 * (m1.get(now) / m1.get(then) - 1),
                   "total_growth_pct": 100 * (20000 / 15000 - 1) if tot.get(pd.Timestamp("2025-10-31")) == 20000 else None,
                   "revenue_growth_pct": 100 * float(np.median(yoy.loc[now])),
                   "basis": "rounded floors from press releases; total customers 15,000 (Jul 2025) to 20,000 (Oct 2025, unchanged since)"})
    return out


def costs():
    c = pd.read_csv(S3B / "peer_costs.csv", parse_dates=["end"])
    rows = []
    for r in c.itertuples():
        rows.append({"id": f"{r.ticker}-{r.period}-{r.end:%Y-%m-%d}", "entity": r.ticker, "company": r.company, "period": r.period,
                     "end": f"{r.end:%Y-%m-%d}", "label": ("FY" + f"{r.end:%Y}" if r.period == "FY" else "TTM " + f"{r.end:%b-%y}"),
                     "revenue_usd_m": r.revenue / 1e6, "revenue_growth_pct": None if pd.isna(r.revenue_growth) else 100 * r.revenue_growth,
                     "gross_margin_pct": 100 * r.gross_margin, "rnd_pct": 100 * r.rnd_pct, "snm_pct": 100 * r.snm_pct, "gna_pct": 100 * r.gna_pct,
                     "op_margin_gaap_pct": 100 * r.op_margin_gaap, "sbc_pct": 100 * r.sbc_pct, "op_margin_ex_sbc_pct": 100 * r.op_margin_ex_sbc,
                     "fcf_margin_pct": 100 * r.fcf_margin, "sales_efficiency": None if pd.isna(r.sales_efficiency) else r.sales_efficiency})
    return rows


def dbx_costs():
    m = pd.read_csv(ROOT / "research" / "step2_missing_disclosures.csv")
    keep = ["subscription_gross_margin_pct", "subscription_gross_margin_nongaap_pct", "gross_margin_pct", "gross_margin_plan_pct",
            "fcf_positive", "fcf_positive_ttm", "adjusted_fcf_positive_ttm"]
    m = m[m.metric.isin(keep)]
    label = {"subscription_gross_margin_pct": "Subscription gross margin", "subscription_gross_margin_nongaap_pct": "Subscription gross margin (non-GAAP)",
             "gross_margin_pct": "Gross margin", "gross_margin_plan_pct": "Gross margin, earlier plan", "fcf_positive": "Free cash flow",
             "fcf_positive_ttm": "Free cash flow, trailing 12 months", "adjusted_fcf_positive_ttm": "Adjusted free cash flow, trailing 12 months"}
    rows = []
    for i, r in enumerate(m.itertuples()):
        v = str(r.value) if pd.notna(r.value) else ""
        num = v.replace(".", "").isdigit()
        if not v:
            shown = "not stated (CEO: it will go lower)"
        elif num:
            shown = {"floor": "above ", "approx": "about ", "forecast": "plan: "}.get(str(r.bound), "") + v + "%"
        else:
            shown = ("expected: " if r.bound == "forecast" else "") + v
        rows.append({"id": f"dbxcost-{i}", "statement_date": r.statement_date, "period": r.period_text, "measure": label[r.metric],
                     "shown": shown, "speaker": r.speaker, "source_type": r.source_type, "source_url": r.source_url})
    return rows


def groups():
    rows = []
    for src, nm in (("sec", "SEC filings (relationship)"), ("hn", "HN job posts (employers)"), ("fed", "Federal contracts (agencies)"),
                    ("stories", "Customer stories (named customers)")):
        f = S3B / f"groups_{src}.csv"
        if not f.exists():
            continue
        g = pd.read_csv(f, parse_dates=["quarter_end"])
        g = g[g.quarter_end.dt.month.isin([1, 4, 7, 10]) & (g.quarter_end >= "2019-01-31") & (g.quarter_end <= "2026-10-31")]
        for r in g.itertuples():
            rows.append({"id": f"{src}-{r.entity}-{r.quarter_end:%Y-%m-%d}", "source": src, "source_name": nm, "entity": r.entity,
                         "quarter_end": f"{r.quarter_end:%Y-%m-%d}", "fiscal_quarter": fiscal_quarter(r.quarter_end),
                         "active": r.active, "new": r.new, "retained": r.retained, "lapsed": r.lapsed, "returned": r.returned,
                         "retention_rate_pct": None if pd.isna(r.retention_rate) else 100 * r.retention_rate,
                         "new_share_pct": None if pd.isna(r.new_share) else 100 * r.new_share,
                         "active_share_pct": None if pd.isna(r.active_share) else 100 * r.active_share})
    return rows


def validate_4a():
    a = pd.read_csv(S3B / "validate_4a.csv")
    nm = {"sec": "SEC filings (relationship)", "hn": "HN job posts (employers)", "fed": "Federal contracts (agencies)",
          "stories": "Customer stories (named customers)"}
    return [{"id": f"{r.source}-{r.signal}-{r.yardstick}", "source": nm.get(r.source, r.source), "pair": r.pair, "points": int(r.n_points),
             "pooled_spearman": r.pooled_spearman, "comps_positive": f"{int(r.comps_positive)} of {int(r.comps_tested)}",
             "per_comp": r.per_comp, "result": "Passes" if r.passes else "Fails"} for r in a.itertuples()]


def validate_4b():
    p = pd.read_csv(S3B / "validate_4b_panel.csv")
    d = pd.read_csv(S3B / "validate_4b_dbx.csv") if (S3B / "validate_4b_dbx.csv").stat().st_size > 1 else pd.DataFrame()
    h = pd.read_csv(S3B / "validate_4b_horizon.csv")
    nm = {"cust_sec": "SEC filings (relationship)", "cust_hn": "HN job posts (employers)", "cust_fed": "Federal contracts (agencies)",
          "cust_stories": "Customer stories (named customers)"}
    vn = {"share_peers_new": "New-company share", "share_peers_active": "Active-company share"}
    rows = []
    for (fam, var), g in p.groupby(["family", "variant"]):
        pool = g[g.passes] if g.passes.any() else g  # best passing spec if any passed, else the lowest ratio
        best = pool.sort_values("ratio").iloc[0]
        dd = d[(d.family == fam) & (d.variant == var)] if len(d) else pd.DataFrame()
        hh = h[(h.family == fam) & (h.variant == var)]
        passes = bool(g.passes.any())
        dbx_ok = bool(len(dd) and dd.passes_dbx.astype(bool).any())
        status = ("Passes as registered; not robust (see note)" if dbx_ok and fam == "cust_sec" else
                  "Passes" if dbx_ok else "Passes on comps only" if passes else "Fails")
        rows.append({"id": f"{fam}-{var}", "source": nm[fam], "signal": vn[var], "specs_tested": int(len(g)),
                     "best_spec": f"lead {int(best.lead)}, {'YoY' if best.target == 'yoy' else 'QoQ'}", "best_ratio": best.ratio,
                     "best_comps_better": f"{int(best.comps_better)} of {int(best.n_comps_tested)}",
                     "dbx_draws_improved_pct": float(100 * dd.dbx_share_improved.max()) if len(dd) else None,
                     "dbx_test_quarters": int(dd.dbx_tests.max()) if len(dd) else None,
                     "horizon_ratio": float(hh.ratio.iloc[0]) if len(hh) and pd.notna(hh.ratio.iloc[0]) else None,
                     "result": status})
    return rows


def diag():
    x = pd.read_csv(S3B / "diag_sec_no_invest.csv")
    x = x[x.test == "panel"].sort_values("ratio")
    b = x.iloc[0]
    return [{"id": "sec-no-invest", "best_ratio": b.ratio, "best_comps_better": f"{int(b.comps_better)} of {int(b.n_comps_tested)}",
             "passes": int(x.passes.sum()), "tests": int(len(x))}]


# Signal-to-driver map (research/step3b_customer_plan.md, "Framework revision")
DRIVERS = [
    # Expansion: are existing customers running more?
    ("Expansion", "npm SQL client share", "Downloads of Databricks' Node.js SQL driver as a share of seven data-platform drivers; npm public download API, monthly from 2022. Apps querying a warehouse in production.",
     "Monitor only: passes the registered rules at the margin, but with the opposite sign (decided 2026-12-06)", "Passes the extended protocol (QoQ): comps error 0.977x, 82% of Databricks draws. Sign check: expected sign on comps, opposite on Databricks", "History from 2022; Free Edition since June 2025"),
    ("Expansion", "PyPI client-library share (pip)", "pip downloads of databricks-sql-connector as a share of seven data-platform client libraries; public PyPI download logs (ClickHouse), monthly from 2021. 97-99% come from Linux: servers and pipelines.",
     "Monitor only: passes the registered rules at the margin, but with the opposite sign (decided 2026-12-06)", "Passes the original protocol (YoY): 72% of draws; not confirmed on comps. Sign check: opposite sign on comps and Databricks", "Fragile: one more test quarter moved it from 84% to 72%"),
    ("Expansion", "Linux share of customer tooling (connector + dbt adapter)", "Linux downloads of Databricks' SQL connector and dbt adapter as a share of the Databricks, Snowflake and BigQuery equivalents; public PyPI logs by operating system, from 2021.",
     "Monitored exhibit", "Not separately tested: it is 97-99% of the client-library downloads above", "Shares of three vendors only"),
    ("Expansion", "dbt adapter share", "pip downloads of dbt-databricks as a share of the Databricks, Snowflake and BigQuery adapters; public PyPI logs. dbt builds production SQL pipelines.",
     "Monitored exhibit", "Untestable: only Snowflake has a public-company adapter", ""),
    ("Expansion", "Product mix: AI, SQL and platform packages", "pip downloads of Databricks' own packages grouped by product line; public PyPI logs. AI packages exist only from 2023-25.",
     "Monitored exhibit", "Too little history to test; compared with disclosed run-rates by product line", "Package installs are a proxy for use, not revenue"),
    ("Expansion", "Databricks Asset Bundles on GitHub", "Public GitHub repositories with a databricks.yml deployment file, by first commit; GitHub code search and GraphQL APIs.",
     "Databricks-only exhibit", "No peer equivalent and history only from 2023, so untestable", "Public repositories only; individuals dominate"),
    ("Expansion", "$1M+ and $10M+ customer counts", "Counts from Databricks press releases and peers' 10-Qs and 10-Ks.",
     "Context for the growth split", "$1M+ customers +54% in the year to Jul 2026 against +32% at Snowflake", "Rounded floors from press releases"),
    # Acquisition: is new demand arriving?
    ("Acquisition", "PyPI desktop installs share", "Windows and macOS downloads of seven client libraries, Databricks' share; public PyPI logs by operating system. People trying a product rather than servers.",
     "Monitor only: passes the 4-quarter test, but with the opposite sign (decided 2026-12-06)", "Passes the 4-quarter test on comps (0.858x, 3 of 5). Sign check: opposite sign on comps", "Databricks check has one test point; Free Edition inflates it after June 2025"),
    ("Acquisition", "SEC filings: companies naming a relationship", "Public companies whose filings describe using or partnering with the platform, trailing 12 months; SEC EDGAR full-text search and filings, sentence-level rules.",
     "Monitored exhibit", "Passes the revenue tests as registered, but not without investment-holding mentions; misses the customer-growth check (0.29). Sign check: expected sign", "Includes funds and SPACs reporting stakes"),
    ("Acquisition", "HN job posts: employers naming the platform", "Employers in the monthly Hacker News 'Who is hiring' threads that name the platform; Algolia HN API.",
     "Monitored exhibit", "Tracks the peers' customer growth (0.32, 4 of 5 comps); no revenue test passes", "About 13 Databricks employers a year"),
    ("Acquisition", "Customer stories: named customers published by each vendor", "Case-study pages on each vendor's website, dated by first capture in the Internet Archive.",
     "Monitored exhibit", "Passes the comps panel test (0.958x, 4 of 5) but worsens Databricks' forecast (13% of draws)", "Marketing output: Databricks roughly tripled story production from 2024"),
    ("Acquisition", "GitHub new repositories share", "New public repositories whose name or description mentions the platform, share of seven platforms; GitHub search API.",
     "Monitored exhibit", "Fails every forecast test", "AI-generated repositories since 2025"),
    ("Acquisition", "Databricks open roles (go-to-market)", "Open roles on Databricks' public Greenhouse job board by function and region; one snapshot.",
     "Context", "Snapshot only; no history to test", ""),
    # Contraction: are customers optimising or leaving?
    ("Contraction (watch)", "Peers' net revenue retention", "Retention as each peer states it in its 10-Qs and 10-Ks.",
     "Watch item", "Snowflake's slowdown came through retention, from 178% (Jan 2022) to 131% (Jan 2024), not lost customers", "Definitions differ by company"),
    ("Contraction (watch)", "Databricks share of server downloads slowing", "The PyPI client and Linux shares above, read as a slowdown flag.",
     "Watch item", "Early-warning rule set before any status was computed", ""),
    # Churn
    ("Churn", "Lapsed companies (SEC, HN)", "Companies in the SEC and HN groups with no record for a year.",
     "Descriptive only", "Small counts; churn is rare and poorly observed", ""),
]


def drivers():
    return [{"id": f"d{i}", "driver": a, "signal": b, "source": c, "role": d, "evidence": e, "caveat": f} for i, (a, b, c, d, e, f) in enumerate(DRIVERS)]


ARCHIVE = [
    ("Wikipedia page views (share of peer median)", "Signal screen", "Fails every forecast test; Datadog's article had automated traffic in 2025 and English Wikipedia views are falling overall", "Acquisition"),
    ("Google Trends topic share", "Signal screen", "Fails every forecast test; every topic falls after Aug 2026", "Acquisition"),
    ("Hacker News mentions share", "Signal screen", "Fails every forecast test; mindshare, not spend. The early-warning status is still shown in section 3f", "Acquisition"),
    ("Hacker News job-post share (all posts)", "Signal screen", "Fails every forecast test; replaced by the employer groups, which track the peers' customer growth", "Acquisition"),
    ("Federal contract awards (Databricks, $ by quarter)", "Signal screen", "Lumpy: one award can dominate a year; replaced by the agency groups", "Acquisition"),
    ("Federal agency groups (Databricks and peers)", "Customer-group tests", "No customer-metric or revenue test passes; the 'Elastic' keyword is about 97% noise (bandages, gloves) and 'Snowflake' about 40%", "Acquisition"),
    ("SEC 'customer' label (filer uses the platform)", "Customer-group tests", "Hand check: 27 of 60 sentences were real use (45%, bar 70%); replaced by 'relationship', as pre-registered", "Acquisition"),
    ("Composite adoption index", "Signal screen", "Worse than the baseline: averaging weak signals adds noise faster than information", "All"),
    ("Absolute download and activity counts", "Signal screen", "Platform totals grow for reasons unrelated to any one vendor (PyPI downloads x40 since 2019); shares are used instead", "All"),
    ("Retention rate of company groups vs NRR", "Customer-group tests", "Only Snowflake reports exact NRR; no source passes the check", "Expansion"),
    ("'Left and came back' and 'likely to convert' groups", "Customer-group tests", "Unobservable for an enterprise platform; returned counts are tiny", "—"),
    ("Open roles over time from archived job boards (Wayback Machine)", "Late probes", "Fails the feasibility rule registered before looking: most careers pages load their job list by script, so archived copies hold no count. Readable only for Databricks (2021–22) and Snowflake, below the 3-comp minimum", "Acquisition"),
    ("Tranco website rank, relative to peers", "Late probes", "Passes the feasibility rule (full coverage; source changes within normal moves) but fails all 4 comps forecast tests (YoY and QoQ, leads 0 and 1; error ratio 1.00–1.02 against a 0.98 bar). Very noisy: Databricks' rank moved from about 9,600 to 229 and back to 2,200 within 2022–23", "Acquisition"),
]


def archive(part5: list[dict]):
    rows = [{"id": f"a{i}", "item": a, "step": b, "why": c, "driver": d} for i, (a, b, c, d) in enumerate(ARCHIVE)]
    rows += part5
    return rows


def bundles():
    b = pd.read_csv(S3B / "github_bundles_quarterly.csv", parse_dates=["quarter_end"])
    b = b[(b.quarter_end >= "2023-01-31") & (b.quarter_end <= "2026-10-31")]
    return [{"id": f"{r.metric}-{r.quarter_end:%Y-%m-%d}", "quarter_end": f"{r.quarter_end:%Y-%m-%d}", "fiscal_quarter": fiscal_quarter(r.quarter_end),
             "metric": r.metric, "value": r.value} for r in b.itertuples()]


def part5_rows():
    """Part 5 probe outcomes, from research/step3b_part5_probe.md (written by the probe)."""
    f = S3B / "part5_outcomes.json"
    return json.loads(f.read_text()) if f.exists() else []


def main():
    w = e4.write
    w("cx_decomp", decomp(), ["export3b", "decomp"], ["data/processed/step3b/decomp.csv"])
    w("cx_decomp_summary", decomp_summary(), ["export3b", "decomp"], ["data/processed/step3b/decomp.csv"])
    w("cx_customers", customers(), ["export3b", "kpis", "decomp"], ["data/processed/step3b/peer_kpis_quarterly.csv", "dbx_customers.csv"])
    w("cx_large", large_growth(), ["export3b", "kpis"], ["data/processed/step3b/peer_kpis_quarterly.csv", "dbx_customers.csv", "comps_revenue_quarterly.csv"])
    w("cx_costs", costs(), ["export3b", "costs"], ["data/processed/step3b/peer_costs.csv (SEC XBRL company facts)"])
    w("cx_dbx_costs", dbx_costs(), ["export3b"], ["research/step2_missing_disclosures.csv"])
    w("cx_groups", groups(), ["export3b", "validate", "secrel", "groups"], ["data/processed/step3b/groups_sec.csv, groups_hn.csv, groups_fed.csv"])
    w("cx_validate_4a", validate_4a(), ["export3b", "validate"], ["data/processed/step3b/validate_4a.csv"])
    w("cx_validate_4b", validate_4b(), ["export3b", "validate"], ["data/processed/step3b/validate_4b_panel.csv, validate_4b_dbx.csv, validate_4b_horizon.csv"])
    w("cx_diag", diag(), ["export3b", "diag"], ["data/processed/step3b/diag_sec_no_invest.csv"])
    w("cx_drivers", drivers(), ["export3b"], ["research/step3b_customer_plan.md (framework revision); research/step3_screening.md"])
    w("cx_bundles", bundles(), ["export3b"], ["data/processed/step3b/github_bundles_quarterly.csv (GitHub code search and GraphQL APIs)"])
    w("cx_archive", archive(part5_rows()), ["export3b"], ["research/step3_screening.md; research/step3b_results.md"])


if __name__ == "__main__":
    main()

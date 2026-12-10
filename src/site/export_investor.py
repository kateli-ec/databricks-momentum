"""Export the datasets of the investor dashboard (seven pages: Momentum, Adoption, Product mix, Competition,
Go-to-market, Forecast, Data and methods).

Every file is read from the same processed outputs as the analyst dashboard, so a number cannot differ between
the two. Dollar fields here are in $M (the analyst dashboard stores whole dollars).

Output: site/investor_data/iv_*.json, each {rows, meta} with the code that made it.

Usage: uv run python -m src.site.export_investor
"""
import json

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED
from src.site import export_step4 as e4

ROOT = e4.ROOT
OUT = ROOT / "site" / "investor_data"
S5 = PROCESSED / "step5"
S4D = ROOT / "site" / "step4_data"
SIG = {"pypi": "PyPI client libraries", "npm": "npm SQL clients", "desktop": "PyPI desktop installs", "dbt": "dbt adapters"}


def write(name, rows, inputs):
    rows = [{k: e4.clean(v) for k, v in r.items()} for r in rows]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": e4.meta(["inv"], inputs)}, ensure_ascii=False))
    print(name, len(rows))


def rows_of(path):
    return json.loads(path.read_text())["rows"]


def main():
    e4.CODE["inv"] = ROOT / "src/site/export_investor.py"
    q = pd.read_csv(PROCESSED / "step2" / "databricks_quarterly.csv")
    hist = q[(q.period_end >= "2022-01-31") & (q.period_end <= "2026-07-31")]
    fc = pd.read_csv(S5 / "forecast.csv")
    b1 = pd.read_csv(S5 / "forecast_b1.csv")
    reg = pd.read_csv(S5 / "forecast_registered.csv")

    # headline: jump-off and the base case, with growth holds and the downside beside it
    j = q[q.period_end == "2026-07-31"].iloc[0]
    head = [{"id": "Q2 FY27", "label": "Jul 31 2026 (rebuilt)", "case": "Rebuilt", "rr": j.rr_p50, "rr_p10": j.rr_p10, "rr_p90": j.rr_p90,
             "yoy_pct": j.yoy_pct_p50, "net_new": j.net_new_p50}]
    for src, case in ((fc, "Base"), (b1, "Growth holds"), (reg, "Downside")):
        for r in src[src.h.isin([1, 2])].itertuples():
            head.append({"id": f"{r.fiscal_quarter}-{case}", "label": f"{pd.Timestamp(r.quarter_end):%b %-d %Y}", "case": case, "rr": r.rr_p50,
                         "rr_p10": r.rr_p10, "rr_p90": r.rr_p90, "yoy_pct": r.yoy_pct_p50, "net_new": r.net_new_p50})
    head.append({"id": "record", "label": "Record quarterly net-new (median path)", "case": "Rebuilt", "net_new": hist.net_new_p50.max()})
    head.append({"id": "avg4", "label": "Average net-new, last four quarters", "case": "Rebuilt", "net_new": hist.net_new_p50.tail(4).mean()})
    write("iv_headline", head, ["data/processed/step2/databricks_quarterly.csv", "data/processed/step5/forecast.csv, forecast_b1.csv, forecast_registered.csv"])

    write("iv_history", [{"id": r.fiscal_quarter, "fiscal_quarter": r.fiscal_quarter, "period_end": r.period_end, "rr": r.rr_p50, "rr_p10": r.rr_p10,
                          "rr_p90": r.rr_p90, "net_new": r.net_new_p50, "net_new_p10": r.net_new_p10, "net_new_p90": r.net_new_p90,
                          "yoy_pct": r.yoy_pct_p50, "disclosed_near": bool(r.level_disclosed_near)} for r in hist.itertuples()],
          ["data/processed/step2/databricks_quarterly.csv"])

    g_all = pd.read_csv(ROOT / "data" / "ground_truth" / "arr_disclosures.csv")
    g = g_all[(g_all.metric == "total_run_rate") & (g_all.kind == "actual") & (g_all.source_type == "company") & (g_all.period_end >= "2022-01-01")].sort_values("period_end")
    write("iv_disclosures", [{"id": f"{r.period_end}-{r.value_usd_m:.0f}", "announce_date": r.announce_date, "period_end": r.period_end,
                              "value": r.value_usd_m, "is_floor": bool(r.is_floor), "stated_yoy_pct": r.stated_yoy_pct, "quote": r.quote,
                              "source_url": r.source_url} for r in g.itertuples()], ["data/ground_truth/arr_disclosures.csv (company run-rate statements)"])

    fan = []
    for r in hist[hist.period_end >= "2024-01-31"].itertuples():
        fan.append({"id": r.fiscal_quarter, "fiscal_quarter": r.fiscal_quarter, "period_end": r.period_end, "kind": "history",
                    "rr": r.rr_p50, "rr_p10": r.rr_p10, "rr_p90": r.rr_p90, "yoy_pct": r.yoy_pct_p50})
    for r, b, d in zip(fc.itertuples(), b1.itertuples(), reg.itertuples()):
        fan.append({"id": r.fiscal_quarter, "fiscal_quarter": r.fiscal_quarter, "period_end": r.quarter_end, "kind": r.status,
                    "rr": r.rr_p50, "rr_p10": r.rr_p10, "rr_p25": r.rr_p25, "rr_p75": r.rr_p75, "rr_p90": r.rr_p90, "yoy_pct": r.yoy_pct_p50,
                    "holds_rr": b.rr_p50, "holds_yoy_pct": b.yoy_pct_p50, "down_rr": d.rr_p50, "down_yoy_pct": d.yoy_pct_p50})
    write("iv_fan", fan, ["data/processed/step2/databricks_quarterly.csv", "data/processed/step5/forecast.csv, forecast_b1.csv, forecast_registered.csv"])

    sc = rows_of(S4D / "fc_scen.json")
    write("iv_scen", [{"id": r["id"], "fiscal_quarter": r["fiscal_quarter"], "status": r["status"], "scenario": r["scenario"], "rr": r["run_rate"] / 1e6,
                       "yoy_pct": r["yoy_pct"], "net_new": r["net_new"] / 1e6, "net_new_basis": r["net_new_basis"],
                       # investor wording: "forecasting" models; Methods keeps "simple", where the reason is given (Kate, 2026-12-08)
                       "description": r["description"].replace("six simple models", "six forecasting models")} for r in sc],
          ["data/processed/step5/scenarios.csv, forecast_b1.csv (via site/step4_data/fc_scen.json)"])

    ss = pd.read_csv(S5 / "scorecard_scenarios.csv")
    write("iv_scorecard", ss.to_dict(orient="records"), ["data/processed/step5/scorecard_scenarios.csv"])
    grid = pd.read_csv(S5 / "scorecard_grid.csv")
    write("iv_grid", grid[["id", "headline_usd_m", "base_pct_rank", "growth_holds_pct_rank", "downside_pct_rank", "verdict"]].to_dict(orient="records"),
          ["data/processed/step5/scorecard_grid.csv"])

    mon = pd.read_csv(S5 / "monitors.csv")
    write("iv_monitors", mon.to_dict(orient="records"), ["data/processed/step5/monitors.csv"])
    write("iv_debates", pd.read_csv(S5 / "debates.csv").to_dict(orient="records"), ["data/processed/step5/debates.csv"])
    write("iv_contest", rows_of(S4D / "fc_contest.json"), ["data/processed/refclass/contest_scores.csv, contest_dm.csv"])
    rk = pd.read_csv(PROCESSED / "step4" / "signal_ranking.csv")
    write("iv_signals", rk.drop(columns=["registered_pass"]).to_dict(orient="records"), ["data/processed/step4/signal_ranking.csv"])
    tests = sum(r["tests"] for r in rows_of(S4D / "sig_tests.json") if r["used_to_choose"]) + len(pd.read_csv(PROCESSED / "step4" / "tranco_tests.csv"))
    write("iv_facts", [{"id": "tests", "value": tests, "label": "Alternative-data tests used to choose (Steps 3, 3b and 4c)"},
                       {"id": "refclass_cases", "value": int(pd.read_csv(PROCESSED / "refclass" / "contest_scores.csv").set_index("id").loc["refclass-h1-C2", "cases"]),
                        "label": "One-quarter reference-class cases in the contest"},
                       {"id": "refclass_companies", "value": json.loads((PROCESSED / "refclass" / "contest_decision.json").read_text())["refclass_companies"],
                        "label": "Companies in the reference class"}],
          ["site/step4_data/sig_tests.json; data/processed/step4/tranco_tests.csv; data/processed/refclass/"])

    ser = pd.DataFrame(rows_of(S4D / "sig_series.json"))
    ser = ser[ser.signal.isin(SIG) & ser.entity.isin(["DBX", "SNOW", "BQ"]) & (ser.quarter_end >= "2022-01-31")]
    # absolute downloads in the quarter: the numerator of the same share variant (sum of the quarter's three months)
    fq = pd.read_csv(PROCESSED / "step3" / "features_quarterly_dbx.csv")
    fv = {sid: (fam, var) for sid, fam, var, *_ in e4.SIGNALS if sid in SIG}
    num = pd.concat([fq[(fq.family == fam) & (fq.variant == var)].assign(signal=sid) for sid, (fam, var) in fv.items()])
    ser = ser.merge(num[["signal", "entity", "quarter_end", "num"]].rename(columns={"num": "downloads"}), on=["signal", "entity", "quarter_end"], how="left")
    assert ser.downloads.notna().all(), "adoption share rows without a download count"
    write("iv_adoption", [dict(r, id=f"{r['signal']}-{r['entity']}-{r['quarter_end']}", signal_name=SIG[r["signal"]]) for r in ser.to_dict(orient="records")],
          ["data/processed/step3/features_quarterly_dbx.csv (via site/step4_data/sig_series.json; downloads = the share's numerator)"])
    os_ = [r for r in rows_of(S4D / "cx_osplit.json")]
    write("iv_osplit", os_, ["PyPI ClickHouse, matched connector and dbt packages (via site/step4_data/cx_osplit.json)"])
    write("iv_mix", rows_of(S4D / "cx_mix.json"), ["PyPI ClickHouse, Databricks packages by line (via site/step4_data/cx_mix.json)"])
    # product-line statements straight from the hand-checked disclosures file: company releases and press reports (marked),
    # each dated as the file dates it (an intra-quarter statement keeps its own date)
    SEGN = {"ai_run_rate": "AI products", "warehousing_run_rate": "Data warehousing (SQL)", "lakebase_run_rate": "Lakebase"}
    seg = g_all[g_all.metric.isin(SEGN) & (g_all.kind == "actual")].sort_values(["metric", "period_end"])
    write("iv_segments", [{"id": f"{SEGN[r.metric]}-{r.period_end}", "period_end": r.period_end, "announce_date": r.announce_date, "segment": SEGN[r.metric],
                           "value": r.value_usd_m, "is_floor": bool(r.is_floor), "stated_yoy_pct": r.stated_yoy_pct, "source_type": r.source_type,
                           "source_title": r.source_title, "source_url": r.source_url} for r in seg.itertuples()],
          ["data/ground_truth/arr_disclosures.csv (product-line statements, company and press)"])

    cp = pd.read_csv(ROOT / "site" / "step1_data" / "comps_quarterly.csv")
    cp = cp[cp.ticker.isin(["SNOW", "MDB", "DDOG", "ESTC"]) & (cp.end >= "2022-01-01")].dropna(subset=["yoy"])
    comp = [{"id": f"{r.ticker}-{r.end}", "entity": r.ticker, "period_end": r.end, "yoy_pct": r.yoy, "run_rate": r.run_rate_m} for r in cp.itertuples()]
    comp += [{"id": f"DBX-{r.period_end}", "entity": "DBX", "period_end": r.period_end, "yoy_pct": r.yoy_pct_p50, "run_rate": r.rr_p50}
             for r in hist[hist.period_end >= "2022-01-31"].dropna(subset=["yoy_pct_p50"]).itertuples()]
    write("iv_comps", comp, ["SEC XBRL quarterly revenue x 4 (site/step1_data/comps_quarterly.csv)", "data/processed/step2/databricks_quarterly.csv (Databricks rebuilt)"])

    # growth at equal scale (src.features.growth_at_scale) and run-rate history vs the peer group
    gsc = pd.read_csv(PROCESSED / "growth_at_scale.csv")
    write("iv_scale", [{"id": f"{'DBX' if r.company == 'Databricks' else r.company}-{r.threshold}", "entity": "DBX" if r.company == "Databricks" else r.company,
                        "threshold": r.threshold, "quarter": r.quarter, "run_rate": r.run_rate_m, "yoy_pct": r.yoy_pct} for r in gsc.itertuples()],
          ["data/processed/growth_at_scale.csv (SEC XBRL quarterly revenue x 4; Databricks rebuilt run-rate)"])
    cq = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv")
    cq = cq[cq.ticker.isin(["SNOW", "TDC", "MDB", "ESTC", "CFLT", "CLDR"]) & (cq.end >= "2019-01-01")]   # the Methods peer group (tab 1d)
    rr = [{"id": f"{r.ticker}-{r.end}", "entity": r.ticker, "period_end": r.end, "run_rate": round(r.run_rate_usd_m, 1)} for r in cq.itertuples()]
    # Databricks on Snowflake's basis too: quarterly revenue x 4 = mean of the quarter's three monthly run-rates, per rebuilt history
    dr = np.load(PROCESSED / "step2" / "databricks_draws.npz")
    gi = {v: i for i, v in enumerate(dr["grid"])}
    def q4(end):
        i = gi.get(end)
        if i is None or i < 2:
            return {}
        v = dr["month_avg"][i - 2:i + 1].mean(axis=0)
        return {"rev_q4": float(np.median(v)), "rev_q4_p10": float(np.percentile(v, 10)), "rev_q4_p90": float(np.percentile(v, 90))}
    rr += [{"id": f"DBX-{r.period_end}", "entity": "DBX", "period_end": r.period_end, "run_rate": r.rr_p50, "rr_p10": r.rr_p10, "rr_p90": r.rr_p90, **q4(r.period_end)}
           for r in q[q.period_end <= "2026-07-31"].itertuples()]
    write("iv_peer_rr", rr, ["data/processed/comps_revenue_quarterly.csv (SEC XBRL quarterly revenue x 4)", "data/processed/step2/databricks_quarterly.csv (Databricks rebuilt)"])

    # stated net revenue retention by company, and the SEC relationship share (the one signal with the expected sign)
    write("iv_nrr", [{k: r[k] for k in ("id", "entity", "period_end", "label", "nrr_pct", "nrr_bound")}
                     for r in rows_of(S4D / "cx_decomp.json") if r["entity"] in ("DBX", "SNOW", "MDB", "DDOG", "ESTC") and r["nrr_pct"] is not None],
          ["Company filings and releases, stated net revenue retention (via site/step4_data/cx_decomp.json)"])
    write("iv_secrel", [{"id": r["id"], "entity": r["entity"], "quarter_end": r["quarter_end"], "fiscal_quarter": r["fiscal_quarter"],
                         "share_pct": r["active_share_pct"], "companies": r["active"]}
                        for r in rows_of(S4D / "cx_groups.json") if r["source"] == "sec"],
          ["SEC EDGAR full-text search, companies naming a relationship (via site/step4_data/cx_groups.json)"])

    # signal map: business driver -> free signal -> result in testing -> caveat (from the Step 4 driver table and the ranking)
    rank = {r["id"]: r for r in rows_of(OUT / "iv_signals.json")}
    tested = {"d0": "npm", "d1": "pypi_client", "d7": "pypi_desktop", "d8": "cust_sec", "d9": "cust_hn", "d10": "cust_stories", "d11": "github_repos"}
    plain = {1: "Predictive: the one signal that passed", 2: "Passed with the wrong sign: treated as chance", 3: "Tracks the story, not predictive", 4: "Not predictive"}
    keep = ["d0", "d1", "d3", "d4", "d8", "d7", "d9", "d10", "d11", "d13"]
    drv = {r["id"]: r for r in rows_of(S4D / "cx_drivers.json")}
    sm = []
    for i, k in enumerate(keep):
        r = drv[k]
        res = plain[rank[tested[k]]["tier"]] if k in tested else ("Watch item, not a forecast input" if r["role"].startswith("Watch") else "Not testable: " + r["evidence"].split(";")[0].split(":")[-1].strip().rstrip(".").replace("Too little history to test", "too little history"))
        sm.append({"id": k, "order": i + 1, "driver": r["driver"].replace(" (watch)", ""), "signal": r["signal"].replace(" (pip)", ""), "result": res,
                   "tier": rank[tested[k]]["tier"] if k in tested else None, "caveat": r["caveat"]})
    write("iv_sigmap", sm, ["site/step4_data/cx_drivers.json", "site/investor_data/iv_signals.json"])

    # paid data that would tighten the estimate most; the valuation item (secondary prices) is left out by design
    write("iv_paid", [r for r in rows_of(S4D / "cx_paid.json") if "valuation" not in r["why"].lower()],
          ["Judgement list from the Step 4 review (via site/step4_data/cx_paid.json)"])

    write("iv_roles", rows_of(S4D / "sig_roles.json"), ["Databricks public job board, one snapshot (via site/step4_data/sig_roles.json)"])
    write("iv_gtm", rows_of(S4D / "cx_gtm.json"), ["Databricks public job board, one snapshot (via site/step4_data/cx_gtm.json)"])
    seg_ = pd.read_csv(S5 / "why_segments.csv")
    write("iv_why", seg_.to_dict(orient="records"), ["data/processed/step5/why_segments.csv"])
    gs = pd.read_csv(S5 / "why_growth_split.csv")
    write("iv_split", gs.to_dict(orient="records"), ["data/processed/step5/why_growth_split.csv"])


if __name__ == "__main__":
    main()

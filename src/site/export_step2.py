"""Export Step 2 results as page datasets: JSON {rows, meta}, where meta carries the code that made
the rows (read from disk, not retyped) and the input files, so a reader can check and rerun them.

Usage: uv run python -m src.site.export_step2      -> site/step2_data/*.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "processed" / "step2"
OUT = ROOT / "site" / "step2_data"

CODE = {
    "reconstruct": ROOT / "src/models/reconstruct.py",
    "inputs": ROOT / "src/models/inputs_databricks.py",
    "rebuild": ROOT / "src/models/rebuild_databricks.py",
    "snow": ROOT / "src/models/validate_snowflake.py",
    "drivers": ROOT / "src/models/drivers.py",
}


def meta(codes, inputs):
    m = [{"label": CODE[c].name, "value": CODE[c].read_text(), "type": "code", "lang": "python"} for c in codes]
    m += [{"label": "Input", "value": i} for i in inputs]
    m.append({"label": "Repository", "value": "github.com/kateli-ec/databricks-altdata (private)"})
    return m


def clean(v):
    if isinstance(v, (float, np.floating)):
        return None if not np.isfinite(v) else round(float(v), 4)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, list):
        return ", ".join(map(str, v))
    return v


# Dollar columns are written in whole US dollars (the models work in $M), so a figure shown as "$7.41B"
# agrees with its cell. site/core.js (S1.rows) applies the same rules in reverse for drawing.
LEVEL_KINDS = {"floor", "approx", "fy_revenue", "fy_revenue_floor"}
USD = {
    "rebuild_q": lambda r: [k for k in r if k.startswith(("rr_p", "trend_p", "net_new_p", "trend_net_new_p", "net_new_ttm_p"))],
    "rebuild_m": lambda r: ["p10", "p50", "p90", "trend_p50"],
    "rebuild_inputs": lambda r: ["value", "p10", "p50", "p90"] if r.get("kind") in LEVEL_KINDS else [],
    "snow_test": lambda r: ["actual", "p10", "p50", "p90", "input_value"],
    "validation": lambda r: ["value", "baseline"] if r.get("unit") == "usd_m" else [],
    "sensitivity": lambda r: ["rr_p50", "net_new_p50"],
    "guidance": lambda r: ["guided", "p10", "p50", "p90"],
    "timing": lambda r: ["disclosed", "p10", "p50", "p90"],
    "reconcile": lambda r: ["provided", "p10", "p50", "p90"],
    "reconcile_sens": lambda r: ["rr_p50_baseline", "rr_p50_with_chart"],
    "drv_nrr": lambda r: [k for k in r if k.startswith(("net_new_p", "existing_min_p"))],
    "drv_customers": lambda r: ["rebuilt_run_rate_p50", "run_rate_per_customer_p50"],
    "drv_lines": lambda r: ["now", "year_ago"],
    "nowcast": lambda r: [k for k in r if k.startswith("rr_p")],
}


def to_usd(name, r):
    r = dict(r)
    if name == "drv_customers" and "run_rate_per_customer_m_p50" in r:
        r["run_rate_per_customer_p50"] = r.pop("run_rate_per_customer_m_p50")
    for k in USD.get(name, lambda r: [])(r):
        v = r.get(k)
        if v is not None and not (isinstance(v, float) and not np.isfinite(v)):
            r[k] = int(round(float(v) * 1e6))
    if name == "validation" and r.get("unit") == "usd_m":
        r["unit"] = "usd"
    return r


# The reasons for each gap between the case's chart and the rebuild quote the chart, so they are not in the public copy.
RECONCILE_REASON = {}


def write(name, rows, codes, inputs):
    rows = [{k: clean(v) for k, v in to_usd(name, r).items()} for r in rows]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta(codes, inputs)}, allow_nan=False))
    print(name, len(rows))


def main():
    chk = json.loads((P / "databricks_checks.json").read_text())
    drv = json.loads((P / "drivers.json").read_text())
    snow = json.loads((P / "snowflake_validation.json").read_text())
    std_in = ["research/step2_disclosure_audit.csv (audited disclosures)", "data/processed/step2/reconstruction_inputs.csv"]

    # quarterly path
    q = pd.read_csv(P / "databricks_quarterly.csv")
    q = q[q.period_end >= "2019-07-31"]
    write("rebuild_q", q.to_dict("records"), ["rebuild", "reconstruct", "inputs"], std_in)

    # monthly band
    m = pd.read_csv(P / "databricks_monthly.csv")
    m = m[m.date >= "2019-06-30"][["date", "p10", "p50", "p90", "trend_p50"]]
    write("rebuild_m", m.to_dict("records"), ["rebuild", "reconstruct", "inputs"], std_in)

    # inputs with fit
    inp = pd.read_csv(P / "reconstruction_inputs.csv")
    fit = pd.read_csv(P / "databricks_input_fit.csv")[["audit_row", "kind", "p10", "p50", "p90"]]
    inp = inp.merge(fit, on=["audit_row", "kind"], how="left")
    inp["id"] = inp.audit_row.astype(str) + "-" + inp.kind
    inp = inp[["id", "audit_row", "date", "kind", "value", "headroom", "sd", "p10", "p50", "p90", "note", "quote", "source_url"]]
    write("rebuild_inputs", inp.to_dict("records"), ["inputs", "rebuild"], ["research/step2_disclosure_audit.csv"])

    # snowflake test, quarter by quarter
    s = pd.read_csv(P / "snowflake_validation_quarters.csv")
    s = s[["end", "run_rate_usd_m", "p10", "p50", "p90"]].rename(columns={"end": "period_end", "run_rate_usd_m": "actual"})
    obs = pd.read_csv(P / "snowflake_degraded_disclosures.csv")
    lv = obs[obs.kind.isin(["floor", "approx"])][["date", "kind", "value"]].rename(columns={"date": "period_end", "kind": "input_kind", "value": "input_value"})
    s = s.merge(lv, on="period_end", how="left")
    write("snow_test", s.to_dict("records"), ["snow", "reconstruct"], ["data/processed/comps_revenue_quarterly.csv (Snowflake, SEC)"])

    # validation summary rows
    ho = chk["holdout_fy25"]; dt = chk["definition_test"]
    val = [
        {"test": "snow_level", "label": "Snowflake: typical error in quarterly run-rate", "value": snow["model"]["level_mape_pct"], "unit": "pct", "baseline": snow["naive"]["level_mape_pct"], "detail": "Rebuilt from Databricks-style floors vs actual 10-Q revenue, 26 quarters; baseline = straight lines through the disclosed figures"},
        {"test": "snow_netnew", "label": "Snowflake: typical error in quarterly net-new ARR", "value": snow["model"]["net_new_mae_usd_m"], "unit": "usd_m", "baseline": snow["naive"]["net_new_mae_usd_m"], "detail": f"Average actual quarterly net-new was ${snow['model']['net_new_mean_true_usd_m']:.0f}M"},
        {"test": "snow_coverage", "label": "Snowflake: share of quarters inside the 80% band", "value": snow["model"]["coverage_80_pct"], "unit": "pct", "baseline": None, "detail": "Above 80% means the bands are, if anything, a little wide"},
        {"test": "snow_nowcast", "label": "Snowflake: trend-only nowcast error, Oct 2026 quarter", "value": snow["nowcast_trend_only"]["error_pct"], "unit": "pct", "baseline": None, "detail": f"Predicted ${snow['nowcast_trend_only']['p50']:.0f}M (80% band ${snow['nowcast_trend_only']['p10']:.0f}–{snow['nowcast_trend_only']['p90']:.0f}M) vs actual ${snow['nowcast_trend_only']['actual']:.0f}M; trend extrapolation misses accelerations"},
        {"test": "fy25_holdout", "label": "FY25 revenue, predicted without it", "value": ho["p50"], "unit": "usd_m", "baseline": 2600, "detail": f"80% band ${ho['p10']:.0f}–{ho['p90']:.0f}M vs reported $2.6B ({ho['error_pct_p50']:+.1f}%)"},
        {"test": "def_month", "label": "Run-rate = latest month x 12: error predicting FY23–FY25 revenue", "value": dt["month"]["rmse_log_pct"], "unit": "pct", "baseline": None, "detail": "Fit without any fiscal-year revenue"},
        {"test": "def_quarter", "label": "Run-rate = latest quarter x 4: error predicting FY23–FY25 revenue", "value": dt["quarter"]["rmse_log_pct"], "unit": "pct", "baseline": None, "detail": "Fit without any fiscal-year revenue"},
    ]
    for k in ("FY23", "FY24", "FY25"):
        val.append({"test": f"def_{k}", "label": f"{k} revenue implied by disclosures alone (month definition)", "value": dt["month"][k]["p50"], "unit": "usd_m", "baseline": dt["month"][k]["reported"], "detail": f"80% band ${dt['month'][k]['p10']:.0f}–{dt['month'][k]['p90']:.0f}M"})
    write("validation", val, ["rebuild", "snow", "reconstruct"], std_in)

    sens = []
    main_q = q.set_index("fiscal_quarter")
    names = {"main": "Main model", "headroom_x0.5": "Floors twice as tight", "headroom_x2": "Floors twice as loose",
             "irregular_1pct": "Quarterly wobble 1%", "irregular_4pct": "Quarterly wobble 4%"}
    for fq in ("Q2 FY26", "Q2 FY27"):
        sens.append({"id": "main-" + fq, "scenario": names["main"], "quarter": fq, "rr_p50": main_q.loc[fq, "rr_p50"],
                     "net_new_p50": main_q.loc[fq, "net_new_p50"], "yoy_pct_p50": main_q.loc[fq, "yoy_pct_p50"]})
    for k, v in chk["sensitivity"].items():
        for x in v["quarters"]:
            if x["fiscal_quarter"] in ("Q2 FY26", "Q2 FY27"):
                sens.append({"id": k + "-" + x["fiscal_quarter"], "scenario": names[k], "quarter": x["fiscal_quarter"], "rr_p50": x["rr_p50"],
                             "net_new_p50": x["net_new_p50"], "yoy_pct_p50": x["yoy_pct_p50"]})
    write("sensitivity", sens, ["rebuild", "reconstruct"], std_in)
    write("guidance", chk["guidance"], ["rebuild"], ["research/step2_disclosure_audit.csv"])
    tim = [{k: v for k, v in r.items() if k != "diagnostics"} for r in chk["timing_loo"]]
    write("timing", tim, ["rebuild"], std_in)
    if "reconcile_provided" in chk:      # absent in the public copy (the case's chart is confidential)
        rec = [r | {"reason": RECONCILE_REASON.get(r["year"], "")} for r in chk["reconcile_provided"] if "p50" in r]
        write("reconcile", rec, ["rebuild"], ["data/ground_truth/provided_series.csv (the case's annual chart)"])
    # sensitivity: the chart fitted as data (src/models/sensitivity_provided.py)
    sp = ROOT / "data" / "processed" / "step5" / "sensitivity_provided.csv"
    if sp.exists():
        CODE["sens_prov"] = ROOT / "src" / "models" / "sensitivity_provided.py"
        rs = pd.read_csv(sp)
        rs = rs[rs.status != "extrapolation"]
        write("reconcile_sens", [{"id": r.id, "case": r.case, "fiscal_quarter": r.fiscal_quarter, "quarter_end": r.quarter_end,
                                  "rr_p50_baseline": r.rr_p50_baseline, "rr_p50_with_chart": r.rr_p50_with_chart,
                                  "change_pct": r.change_pct} for r in rs.itertuples()],
              ["sens_prov"], ["data/processed/step5/sensitivity_provided.csv"])

    write("drv_nrr", drv["nrr_bridge"], ["drivers"], ["data/processed/step2/databricks_draws.npz", "research/step2_disclosure_audit.csv"])
    write("drv_customers", [{**r, "id": r["date"] + "-" + r["tier"]} for r in drv["customers"]], ["drivers"], ["research/step2_disclosure_audit.csv"])
    write("drv_pareto", drv["pareto_tail"], ["drivers"], ["research/step2_disclosure_audit.csv"])
    pl = drv["product_lines"]
    rows = [{"line": l["line"], "now": l["now"], "year_ago": l["year_ago"], "now_bound": l["now_bound"], "year_ago_basis": l["year_ago_basis"], "quote": l["quote"], "source_url": l["source_url"]} for l in pl["lines"]]
    r = pl["remainder"]
    rows.append({"line": "Everything else (data engineering, interactive, platform)", "now": r["now_p50"], "year_ago": r["year_ago_p50"], "now_bound": f"rebuilt total minus named lines; 80% band ${r['now_p10']:.0f}–{r['now_p90']:.0f}M", "year_ago_basis": "rebuilt total minus named lines", "quote": "", "source_url": ""})
    rows.append({"line": "Total (rebuilt)", "now": pl["total_p50"], "year_ago": pl["total_prev_p50"], "now_bound": "reconstruction median", "year_ago_basis": "reconstruction median", "quote": "", "source_url": ""})
    for r_ in rows:
        r_["growth_pct"] = (r_["now"] / r_["year_ago"] - 1) * 100 if r_["year_ago"] else None
        r_["share_net_new_pct"] = (r_["now"] - r_["year_ago"]) / (pl["total_p50"] - pl["total_prev_p50"]) * 100
    write("drv_lines", rows, ["drivers"], ["research/step2_disclosure_audit.csv", "data/processed/step2/databricks_draws.npz"])

    nc = json.loads((P / "nowcast_preregistered.json").read_text())
    ncr = []
    for lab in ("Q3 FY27", "Q4 FY27"):
        v = nc[lab]
        ncr.append({"quarter": lab, "period_end": v["period_end"], **{f"rr_{k}": x for k, x in v["run_rate"].items()},
                    **{f"yoy_{k}": x for k, x in v["yoy_pct"].items()}, **{f"p_above_{k}": x for k, x in v["p_run_rate_above"].items()},
                    "p_yoy_above_80": v["p_yoy_above_80"], "registered_at_utc": nc["registered_at_utc"]})
    write("nowcast", ncr, ["rebuild", "reconstruct"], std_in)


if __name__ == "__main__":
    main()

"""Build a one-page review of Step 3 (signals, cleaning, selection) from the processed CSVs.

Every number on the page is computed here from data/processed/step3/ or read from the research
notes; nothing is typed by hand. Output: site/review_step3.html (a self-contained page).

Usage: uv run python -m src.site.review_step3
"""
import html
import json
import re

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, ROOT

S3 = PROCESSED / "step3"
OUT = ROOT / "site" / "review_step3.html"

FAMILY_NAMES = {
    "pypi_client": "PyPI client libraries", "pypi_dbt": "PyPI dbt adapters", "npm": "npm SQL packages",
    "wikipedia": "Wikipedia pageviews", "trends": "Google Trends topics", "hn_mentions": "Hacker News mentions",
    "hn_hiring": "Hacker News job posts", "stackoverflow": "Stack Overflow questions",
    "pypi_desktop": "PyPI desktop installs", "pypi_basket": "PyPI package baskets", "sec_mentions": "SEC filing mentions",
    "github_repos": "GitHub new repositories", "composite": "Composite adoption index",
}
VARIANT_NAMES = {
    "share_peers_pip": "share of 7 client libraries (pip)", "share_total_all": "share of all PyPI",
    "share_peers": "share of peers", "per_total": "share of all activity", "share_peermed": "ratio to median peer",
    "share_basket": "share of reference basket", "share_basket_pip": "share of reference basket (pip)",
    "share_peers_all": "share of peers (all installers)", "share_peermed_pip": "ratio to median peer (pip)",
    "share_sqlpeers_pip": "share of SQL peers (pip)", "share_sqlpeers_all": "share of SQL peers", "equal_weight_z": "equal-weight index",
}
REASON = {  # why a family ends where it does (from research/step3_screening.md)
    "pypi_dbt": "Only Snowflake has a public-company dbt adapter, so the comps test cannot pass",
    "trends": "Expected sign in at most 3 of 5 comps",
    "stackoverflow": "One public comp; too few recent questions to measure current quarters",
}


def q_order(fq: str) -> tuple:
    return int(fq[-2:]), int(fq[1])


def target():
    t = pd.read_csv(S3 / "dbx_relative_target.csv")
    return [{"q": r.fiscal_quarter, "dbx": 100 * (np.exp(r.dbx_yoy_log_p50) - 1), "peer": 100 * (np.exp(r.peer_rev_yoy_log) - 1),
             "lo": 100 * r.rel_yoy_log_p10, "mid": 100 * r.rel_yoy_log_p50, "hi": 100 * r.rel_yoy_log_p90} for r in t.itertuples()]


def signal():
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv")
    s = q[(q.family == "pypi_client") & (q.variant == "share_sqlpeers_pip") & q.entity.isin(["DBX", "SNOW", "BQ"])]
    p = s.pivot(index="fiscal_quarter", columns="entity", values="value")
    p = p.dropna().loc[sorted(p.dropna().index, key=q_order)]
    a = q[(q.family == "pypi_client") & (q.variant == "share_peers_pip") & (q.entity == "DBX")].set_index("fiscal_quarter")
    return {"sql": [{"q": i, **{k: 100 * float(v) for k, v in r.items()}} for i, r in p.iterrows()],
            "sel": [{"q": i, "v": 100 * float(a.loc[i, "value"])} for i in sorted(a.index, key=q_order)]}


def scorecard():
    s1 = pd.read_csv(S3 / "screen_stage1.csv")
    ch = pd.read_csv(S3 / "screen_stage1_choice.csv")
    s2 = pd.read_csv(S3 / "screen_stage2.csv")
    rows = []
    for fam in FAMILY_NAMES:
        fam_s1 = s1[s1.family == fam]
        best = fam_s1.sort_values("pooled_within_r", ascending=False).head(1)
        for kind in ("relative", "absolute"):
            c = ch[(ch.family == fam) & (ch.kind == kind)]
            if c.empty:
                if kind == "relative" and fam in REASON:
                    b = fam_s1[fam_s1.kind == "relative"].sort_values("n_positive", ascending=False).head(1)
                    rows.append({"family": FAMILY_NAMES[fam], "kind": kind, "variant": "", "lead": "",
                                 "s1": f"{int(b.n_positive.iloc[0])} of {int(b.n_comps.iloc[0])}" if len(b) else "—",
                                 "r": "", "s2": "", "mae": "", "status": "Fails", "why": REASON[fam]})
                continue
            c = c.iloc[0]
            r2 = s2[(s2.family == fam) & (s2.variant == c.variant)]
            r2 = r2.iloc[0] if len(r2) else None
            passed = r2 is not None and bool(r2.passes_fit) and bool(r2.passes_history)
            if r2 is None or r2.n_test == 0:
                why, s2txt, mae = "Too few overlapping quarters to test out of sample", "—", ""
            else:
                s2txt = f"{100 * r2.share_draws_improved:.0f}%"
                mae = f"{r2.mae_base_pp:.1f} → {r2.mae_signal_pp:.1f}"
                why = "" if passed else f"Improves the forecast in {s2txt} of draws (70% required)"
            if passed and kind == "absolute":
                status, why = "Passes, not used", "Measures platform shifts; its cycle information is already in peer revenue"
            else:
                status = "Selected" if passed else "Fails"
            rows.append({"family": FAMILY_NAMES[fam], "kind": kind, "variant": VARIANT_NAMES.get(c.variant, c.variant),
                         "lead": int(c.lead), "s1": f"{int(c.n_positive)} of {int(c.n_comps)}", "r": f"{c.pooled_within_r:+.2f}",
                         "s2": s2txt, "mae": mae, "status": status, "why": why})
    return rows


def extended():
    """Best panel result per family and target (relative variants), plus Databricks confirmation."""
    p = pd.read_csv(S3 / "ext_panel.csv")
    d = pd.read_csv(S3 / "ext_dbx.csv") if (S3 / "ext_dbx.csv").stat().st_size > 1 else pd.DataFrame()
    rows = []
    for fam in FAMILY_NAMES:
        if fam == "stackoverflow":
            continue
        for target in ("yoy", "qoq"):
            g = p[(p.family == fam) & (p.target == target) & (p.kind == "relative")]
            if g.empty:
                continue
            g3 = g[g.n_comps_tested >= 3]
            if g3.empty:
                rows.append({"family": FAMILY_NAMES[fam], "target": target.upper(), "variant": "", "lead": "", "n": "",
                             "ratio": "", "better": "", "dbx": "", "status": "Fails", "why": "Exists for fewer than 3 comps"})
                continue
            b = g3.sort_values("ratio").iloc[0]
            conf = d[(d.family == fam) & (d.target == target) & (d.kind == "relative")] if len(d) else d
            dbx = f"{100 * conf.dbx_share_improved.iloc[0]:.0f}%" if len(conf) and conf.dbx_tests.iloc[0] else ""
            if b.passes and len(conf) and bool(conf.passes_dbx.iloc[0]):
                status, why = "Passes", ""
            elif b.passes:
                status, why = "Fails", f"Passes on comps; hurts on Databricks ({dbx} of draws improved, 50% required)"
            else:
                bits = []
                if b.ratio > 0.98:
                    bits.append(f"error ratio {b.ratio:.3f} (0.98 or lower required)")
                if b.comps_better / b.n_comps_tested < 0.6:
                    bits.append(f"better at {int(b.comps_better)} of {int(b.n_comps_tested)} comps")
                status, why = "Fails", "; ".join(bits).capitalize()
            rows.append({"family": FAMILY_NAMES[fam], "target": target.upper(), "variant": VARIANT_NAMES.get(b.variant, b.variant),
                         "lead": int(b.lead), "n": int(b.n_forecasts), "ratio": f"{b.ratio:.3f}",
                         "better": f"{int(b.comps_better)} of {int(b.n_comps_tested)}", "dbx": dbx, "status": status, "why": why})
    return rows


def test_counts():
    s1 = len(pd.read_csv(S3 / "screen_stage1.csv"))
    s2 = len(pd.read_csv(S3 / "screen_stage2.csv"))
    pn = len(pd.read_csv(S3 / "ext_panel.csv"))
    dx = len(pd.read_csv(S3 / "ext_dbx.csv"))
    dg = len(pd.read_csv(S3 / "screen_stage2_diagnostic_all_variants.csv"))
    return {"t_s1": s1, "t_s2": s2, "t_panel": pn, "t_dbx": dx, "t_all": s1 + s2 + pn + dx, "t_diag": dg,
            "t_grand": s1 + s2 + pn + dx + dg, "t_panel_pass": int(pd.read_csv(S3 / "ext_panel.csv").passes.sum())}


def npm_summary():
    """The specification that passes the extended protocol (npm share of peers, QoQ)."""
    d = pd.read_csv(S3 / "ext_dbx.csv")
    r = d[d.passes_dbx.astype(bool)].iloc[0]
    p = pd.read_csv(S3 / "ext_panel.csv")
    b = p[(p.family == r.family) & (p.variant == r.variant) & (p.lead == r.lead) & (p.target == r.target) & (p.kind == r.kind)].iloc[0]
    sel = p[(p.family == "pypi_client") & (p.variant == "share_peers_pip") & (p.lead == 0) & (p.kind == "relative")].set_index("target")
    return {"npm_share": round(100 * r.dbx_share_improved), "npm_base": round(r.dbx_mae_base_pp, 1), "npm_sig": round(r.dbx_mae_signal_pp, 1),
            "npm_ntest": int(r.dbx_tests), "npm_ratio": f"{b.ratio:.3f}", "npm_n": int(b.n_forecasts),
            "npm_better": f"{int(b.comps_better)} of {int(b.n_comps_tested)}",
            "pypi_ratio_yoy": f"{sel.loc['yoy', 'ratio']:.2f}", "pypi_ratio_qoq": f"{sel.loc['qoq', 'ratio']:.2f}"}


def platforms():
    so = pd.read_csv(S3 / "stackexchange_quarterly.csv", parse_dates=["quarter_end"]).drop_duplicates("quarter_end")
    so = so.groupby(so.quarter_end.dt.year).total_questions.agg(["sum", "count"])
    so = so[so["count"] == 4]["sum"]
    py = pd.read_csv(S3 / "pypi_total_monthly.csv", parse_dates=["month"])
    py = py[~py.partial_month]
    pyy = py.groupby(py.month.dt.year).downloads.agg(["sum", "count"])
    wk = pd.read_csv(S3 / "wikipedia_monthly.csv").drop_duplicates("month")
    wk["y"] = wk.month.str[:4].astype(int)
    wky = wk.groupby("y").total_views.mean()
    years = list(range(2019, 2027))
    return [{"y": y, "so": float(so.get(y, np.nan)) if y in so.index else None,
             "py": float(pyy.loc[y, "sum"]) if y in pyy.index else None,
             "py_partial": bool(y in pyy.index and pyy.loc[y, "count"] < 12),
             "wk": float(wky.get(y)) if y in wky.index else None} for y in years]


def snow_absolute():
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    s = c[(c.entity == "SNOW") & (c.family == "pypi_client") & (c.variant == "share_total_all")].dropna(subset=["yoy_log", "rev_yoy_log"])
    s = s.sort_values("quarter_end").tail(8)
    return [{"q": d.strftime("%b %Y"), "dl": 100 * (np.exp(a) - 1), "rev": 100 * (np.exp(b) - 1)} for d, a, b in zip(s.quarter_end, s.yoy_log, s.rev_yoy_log)]


def mindshare():
    m = pd.read_csv(S3 / "hn_mentions_monthly.csv")
    m["y"] = m.month.str[:4].astype(int)
    m["items"] = m.stories + m.comments
    p = m.pivot_table(index="y", columns="series", values="items", aggfunc="sum")
    w = pd.read_csv(S3 / "wikipedia_monthly.csv")
    w["y"] = w.month.str[:4].astype(int)
    wp = w.pivot_table(index="y", columns="series", values="value", aggfunc="sum")
    years = list(range(2019, 2027))
    hn = [{"y": y, "v": 100 * p.loc[y, "databricks"] / (p.loc[y, "databricks"] + p.loc[y, "snowflake"])} for y in years]
    wk = [{"y": y, "v": 100 * wp.loc[y, "Databricks"] / (wp.loc[y, "Databricks"] + wp.loc[y, "Snowflake"])} for y in years]
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv")
    d = q[(q.family == "pypi_dbt") & (q.variant == "share_peers_pip") & (q.entity == "DBX")]
    dbt = [{"q": r.fiscal_quarter, "v": 100 * r.value} for r in sorted(d.itertuples(), key=lambda r: q_order(r.fiscal_quarter))]
    gq = q[(q.family == "github_repos") & (q.variant == "share_peers") & (q.entity == "DBX") & (q.quarter_end >= "2019-01-01")]
    gh = [{"q": r.fiscal_quarter, "v": 100 * r.value} for r in sorted(gq.itertuples(), key=lambda r: q_order(r.fiscal_quarter))]
    s = pd.read_csv(S3 / "sec_mentions_monthly.csv")
    s = s[s.month.str[5:7] == "10"].pivot(index="month", columns="entity", values="distinct_companies_ttm")
    sec = [{"y": int(m[:4]), "DBX": int(r.DBX), "SNOW": int(r.SNOW), "MDB": int(r.MDB), "DDOG": int(r.DDOG)} for m, r in s.iterrows() if int(m[:4]) >= 2018]
    return {"hn": hn, "wk": wk, "dbt": dbt, "gh": gh, "sec": sec}


def npm_series():
    q = pd.read_csv(S3 / "features_quarterly_dbx.csv")
    d = q[(q.family == "npm") & (q.variant == "share_peers") & (q.entity == "DBX")]
    return [{"q": r.fiscal_quarter, "v": 100 * r.value} for r in sorted(d.itertuples(), key=lambda r: q_order(r.fiscal_quarter))]


def left_out():
    md = (ROOT / "research" / "step3_candidates.md").read_text()
    sec = md.split("## 4. Left out, with reasons")[1].split("\n## ")[0]
    rows = [l for l in sec.splitlines() if l.startswith("| ") and not l.startswith("| Idea") and not l.startswith("|---")]
    out = []
    for l in rows:
        cells = [c.strip() for c in l.strip("|").split("|")]
        out.append({"idea": cells[0], "tells": cells[1], "paid": cells[2], "why": cells[3]})
    return out


def summary():
    s2 = pd.read_csv(S3 / "screen_stage2.csv")
    sel = s2[(s2.family == "pypi_client") & (s2.variant == "share_peers_pip")].iloc[0]
    t = pd.read_csv(S3 / "dbx_relative_target.csv")
    return {"share": round(100 * sel.share_draws_improved), "base": round(sel.mae_base_pp, 1), "sig": round(sel.mae_signal_pp, 1),
            "ntest": int(sel.n_test), "prem_last": round(100 * t.rel_yoy_log_p50.iloc[-1]), "q_last": t.fiscal_quarter.iloc[-1],
            "prem_fy23": round(100 * t[t.fiscal_quarter.str.endswith("FY23")].rel_yoy_log_p50.mean()),
            "peer_last": round(100 * (np.exp(t.peer_rev_yoy_log.iloc[-1]) - 1)),
            "dbx_last": round(100 * (np.exp(t.dbx_yoy_log_p50.iloc[-1]) - 1)),
            "n_pairs": int(len(pd.read_csv(S3 / "screen_stage1.csv")))}


def step3b():
    """Step 3b tables (growth split, customers, costs, drivers, validation, archive), shared with Tab 3."""
    from src.site import export_step3b as x
    from src.site.export_step4 import tests_3b
    costs = pd.DataFrame(x.costs())
    latest = costs.sort_values("end").groupby("entity").tail(1).sort_values("revenue_usd_m", ascending=False)
    t3b = tests_3b()
    used = sum(r["tests"] for r in t3b if r["used_to_choose"])
    diag = sum(r["tests"] for r in t3b if not r["used_to_choose"])
    dec = {r["id"]: r for r in x.decomp()}
    lg = {r["entity"]: r for r in x.large_growth()}
    return {"decsum": x.decomp_summary(), "large": x.large_growth(), "costs": latest.to_dict("records"),
            "dbxcosts": x.dbx_costs(), "drivers": x.drivers(), "v4a": x.validate_4a(), "v4b": x.validate_4b(),
            "archive": [{**r, "why": re.sub(r"(?:in section|in) 3[a-h]\b", "in dashboard Tab 3", r["why"])} for r in x.archive(x.part5_rows())], "diag": x.diag()[0]}, {
            "t3b_used": used, "t3b_diag": diag,
            "dbx_exist_jan26": round(dec["DBX-2026-01-31"]["existing_pts"]), "dbx_growth_jan26": round(dec["DBX-2026-01-31"]["growth_pct"]),
            "dbx_large_g": round(lg["DBX"]["large_growth_pct"]), "snow_large_g": round(lg["SNOW"]["large_growth_pct"]),
            "diag_ratio": f"{x.diag()[0]['best_ratio']:.3f}"}


def build():
    data = {"target": target(), "signal": signal(), "score": scorecard(), "plat": platforms(), "snow": snow_absolute(),
            "mind": mindshare(), "left": left_out(), "sum": summary(), "ext": extended()}
    data["sum"].update(test_counts())
    data["sum"].update(npm_summary())
    b, bs = step3b()
    data["b"] = b
    data["sum"].update(bs)
    hz = pd.read_csv(S3 / "hz_panel.csv")
    data["sum"]["t_hz"] = int((hz.n_forecasts > 0).sum())
    data["sum"]["t_used_total"] = data["sum"]["t_all"] + data["sum"]["t_hz"] + bs["t3b_used"]
    data["sum"]["t_total"] = data["sum"]["t_used_total"] + data["sum"]["t_diag"] + bs["t3b_diag"]
    data["npm"] = npm_series()
    tpl = (ROOT / "src" / "site" / "review_step3_template.html").read_text()
    payload = json.dumps(data, default=float).replace("</", "<\\/")
    page = tpl.replace("/*DATA*/", payload)
    s = data["sum"]
    for k, v in s.items():
        page = page.replace("{{" + k + "}}", html.escape(str(v)))
    assert not re.search(r"\{\{\w+\}\}", page), "unfilled placeholder"
    OUT.write_text(page)
    print(OUT, len(page))


if __name__ == "__main__":
    build()

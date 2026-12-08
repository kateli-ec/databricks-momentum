"""Step 3b Part 4: validate customer-group signals (research/step3b_customer_plan.md, written before this ran).

Groups are rebuilt from event tables (unit, entity, date) at any quarter end, because the comps' own
fiscal quarters end in different months. Window = the 12 months ending at the quarter end.
  active(t)   units with an event in (t-12m, t]
  new(t)      active(t) with no event on or before t-12m
  retained(t) active(t) and active(t-4q)
  lapsed(t)   active(t-4q) and not active(t)
  returned(t) active(t), not active(t-4q), not new

4a  Does the signal measure its customer group? Comps only, each comp's fiscal-year-end quarters (no
    overlapping windows). Pairs: new count (YoY log of count+1) vs customer growth and large-customer
    growth; active count YoY vs customer growth; retention rate vs NRR (exact values only).
    Pass: pooled Spearman >= 0.3 and positive at >= 3 comps with >= 4 points each.
4b  Does it improve the revenue forecast? The Step 3 protocols unchanged (extended panel test with
    YoY/QoQ targets and leads 0-2, Databricks confirmation at 50% of draws, 4-quarter test), for
    new-company share and active share of each source.

Outputs (data/processed/step3b/): groups_<source>.csv, validate_4a.csv, validate_4b_panel.csv,
validate_4b_dbx.csv, validate_4b_horizon.csv, validate_summary.json
Usage: uv run python -m src.models.customer_validate
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src.collectors.common import PROCESSED
from src.models import screen_extended as ext
from src.models import screen_horizon as hz
from src.models.screen_features import LAST_TARGET

S3, S3B = PROCESSED / "step3", PROCESSED / "step3b"
COMPS = ["SNOW", "MDB", "DDOG", "ESTC", "CFLT"]
MIN_RHO, MIN_COMPS_POS, MIN_POINTS = 0.3, 3, 4
# Entity codes used by the HN and federal event tables -> the Step 3 codes. Redshift stays in the HN
# share base (as in the Step 3 hn_hiring family); the broader databricks_any term is not a platform.
ENTITY_MAP = {"databricks": "DBX", "snowflake": "SNOW", "bigquery": "BQ", "mongodb": "MDB", "datadog": "DDOG",
              "elasticsearch": "ESTC", "elastic": "ESTC", "kafka_confluent": "CFLT", "confluent": "CFLT", "redshift": "RS"}
FY_END_MONTH = {"SNOW": 1, "MDB": 1, "DDOG": 12, "ESTC": 4, "CFLT": 12}


def _qe(d) -> pd.Timestamp:
    return pd.Timestamp(d) + pd.offsets.MonthEnd(0)


def groups_at(ev: pd.DataFrame, entity: str, t: pd.Timestamp) -> dict:
    """ev: unit, entity, date. Counts of each group for one entity at quarter end t."""
    e = ev[ev.entity == entity]
    t = _qe(t)
    t4 = _qe(t - pd.DateOffset(months=12))
    t8 = _qe(t - pd.DateOffset(months=24))
    act = set(e[(e.date > t4) & (e.date <= t)].unit)
    act4 = set(e[(e.date > t8) & (e.date <= t4)].unit)
    before = set(e[e.date <= t4].unit)
    new = act - before
    ret = act & act4
    lapsed = act4 - act
    returned = act - act4 - new
    return {"active": len(act), "new": len(new), "retained": len(ret), "lapsed": len(lapsed),
            "returned": len(returned), "active_prev": len(act4),
            "retention_rate": len(ret) / len(act4) if act4 else np.nan}


def build_groups(ev: pd.DataFrame, dates: dict[str, list]) -> pd.DataFrame:
    """dates: entity -> quarter ends to evaluate. Shares are taken across every entity in ev at the
    same date, so for a comp's own quarter end all platforms are counted over that same window."""
    ents = sorted(ev.entity.unique())
    rows = []
    allq = sorted({_qe(d) for v in dates.values() for d in v})
    first = ev.date.min()
    for t in allq:
        if t < first + pd.DateOffset(months=24):  # need a prior window and some history before it
            continue
        g = {e: groups_at(ev, e, t) for e in ents}
        tn, ta = sum(v["new"] for v in g.values()), sum(v["active"] for v in g.values())
        for e in ents:
            if t in {_qe(d) for d in dates.get(e, [])}:
                rows.append({"entity": e, "quarter_end": t, **g[e],
                             "new_share": g[e]["new"] / tn if tn else np.nan,
                             "active_share": g[e]["active"] / ta if ta else np.nan})
    return pd.DataFrame(rows)


def load_events() -> dict[str, pd.DataFrame]:
    out = {}
    f = S3B / "sec_filing_labels.csv"
    if f.exists() and (S3B / "sec_groups_meta.json").exists():
        s = pd.read_csv(f, parse_dates=["file_date"])
        meta = json.loads((S3B / "sec_groups_meta.json").read_text())
        primary = meta.get("primary_definition", "customer")
        keep = {"customer"} if primary == "customer" else {"customer", "partner"}
        s = s[s.filing_label.isin(keep)]
        out["sec"] = s.rename(columns={"cik": "unit", "file_date": "date"})[["unit", "entity", "date"]]
    f = S3B / "hn_employer_events.csv"
    if f.exists():
        h = pd.read_csv(f)
        h["date"] = pd.to_datetime(h.month + "-01") + pd.offsets.MonthEnd(0)
        h = h[h.entity.isin(ENTITY_MAP)].assign(entity=lambda d: d.entity.map(ENTITY_MAP))
        out["hn"] = h.rename(columns={"employer": "unit"})[["unit", "entity", "date"]]
    f = S3B / "fed_agency_events.csv"
    if f.exists():
        g = pd.read_csv(f, parse_dates=["date"])
        g["entity"] = g.entity.map(ENTITY_MAP)
        out["fed"] = g.rename(columns={"agency": "unit"})[["unit", "entity", "date"]].dropna()
    for extra in sorted(S3B.glob("events_*.csv")):  # Part 5 sources that passed their probe
        e = pd.read_csv(extra, parse_dates=["date"])
        out[extra.stem.replace("events_", "")] = e[["unit", "entity", "date"]]
    return out


def comp_dates() -> dict[str, list]:
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    d = {e: sorted(c[c.entity == e].quarter_end.unique()) for e in COMPS}
    dbx = pd.read_csv(S3 / "features_quarterly_dbx.csv", parse_dates=["quarter_end"])
    d["DBX"] = sorted(dbx.quarter_end.unique())
    return d


def kpis() -> pd.DataFrame:
    k = pd.read_csv(S3B / "peer_kpis_quarterly.csv", parse_dates=["period_end"]).sort_values(["ticker", "period_end"])
    k["quarter_end"] = k.period_end.map(_qe)
    for col, out in (("customers_total", "cust_yoy"), ("customers_large", "large_yoy")):
        prev = k[["ticker", "quarter_end", col]].copy()
        prev["quarter_end"] = prev.quarter_end.map(lambda d: _qe(d + pd.DateOffset(months=12)))
        k = k.merge(prev.rename(columns={col: col + "_prev"}), on=["ticker", "quarter_end"], how="left")
        k[out] = np.log(k[col] / k[col + "_prev"])
    k["nrr_exact"] = np.where(k.nrr_bound == "exact", k.nrr_value, np.nan)
    return k.rename(columns={"ticker": "entity"})


def test_4a(gr: pd.DataFrame, k: pd.DataFrame, source: str) -> list[dict]:
    g = gr[gr.entity.isin(COMPS)].copy()
    g = g[g.apply(lambda r: r.quarter_end.month == FY_END_MONTH[r.entity], axis=1)].sort_values(["entity", "quarter_end"])
    g["new_yoy"] = g.groupby("entity").new.transform(lambda s: np.log((s + 1) / (s.shift(1) + 1)))
    g["active_yoy"] = g.groupby("entity").active.transform(lambda s: np.log((s + 1) / (s.shift(1) + 1)))
    # consecutive fiscal years only
    gap = g.groupby("entity").quarter_end.diff().dt.days
    g.loc[(gap - 365).abs() > 20, ["new_yoy", "active_yoy"]] = np.nan
    m = g.merge(k[["entity", "quarter_end", "cust_yoy", "large_yoy", "nrr_exact"]], on=["entity", "quarter_end"], how="left")
    out = []
    for sig, yard, label in (("new_yoy", "cust_yoy", "New companies vs customer growth"),
                             ("new_yoy", "large_yoy", "New companies vs large-customer growth"),
                             ("active_yoy", "cust_yoy", "Active companies vs customer growth"),
                             ("retention_rate", "nrr_exact", "Retention rate vs NRR")):
        d = m[[sig, yard, "entity"]].replace([np.inf, -np.inf], np.nan).dropna()
        per = {}
        for e, x in d.groupby("entity"):
            if len(x) >= MIN_POINTS and x[sig].nunique() > 1 and x[yard].nunique() > 1:
                per[e] = spearmanr(x[sig], x[yard]).statistic
        rho = spearmanr(d[sig], d[yard]).statistic if len(d) >= 5 else np.nan
        pos = sum(v > 0 for v in per.values())
        out.append({"source": source, "pair": label, "signal": sig, "yardstick": yard, "n_points": len(d),
                    "pooled_spearman": rho, "comps_tested": len(per), "comps_positive": pos,
                    "per_comp": "; ".join(f"{e} {v:+.2f}" for e, v in per.items()),
                    "passes": bool(np.isfinite(rho) and rho >= MIN_RHO and pos >= MIN_COMPS_POS)})
    return out


def features(gr: pd.DataFrame, source: str) -> pd.DataFrame:
    """Signal rows in the Step 3 feature format: family, entity, variant, quarter_end, yoy_log, qoq_log."""
    rows = []
    for var, col in (("share_peers_new", "new_share"), ("share_peers_active", "active_share")):
        f = gr[["entity", "quarter_end", col]].rename(columns={col: "value"}).sort_values(["entity", "quarter_end"]).copy()
        f["value"] = f.value.where(f.value > 0)
        for lagq, out in ((4, "yoy_log"), (1, "qoq_log")):
            p = f[["entity", "quarter_end", "value"]].copy()
            p["quarter_end"] = p.quarter_end.map(lambda d: _qe(d + pd.DateOffset(months=3 * lagq)))
            f = f.merge(p.rename(columns={"value": out + "_p"}), on=["entity", "quarter_end"], how="left")
            f[out] = np.log(f.value / f[out + "_p"])
        f["family"], f["variant"] = f"cust_{source}", var
        rows.append(f[["family", "entity", "variant", "quarter_end", "value", "yoy_log", "qoq_log"]])
    out = pd.concat(rows, ignore_index=True)
    return out.replace([np.inf, -np.inf], np.nan)


def test_4b(feat: pd.DataFrame) -> tuple[list, list, list]:
    c = pd.read_csv(S3 / "features_quarterly_comps.csv", parse_dates=["quarter_end"])
    tcols = ["entity", "quarter_end", "rev_yoy_log", "rev_qoq_log", "rel_rev_yoy_log", "rel_rev_qoq_log"]
    tg = c[tcols].drop_duplicates(["entity", "quarter_end"])
    fc = feat[feat.entity.isin(COMPS)].merge(tg, on=["entity", "quarter_end"], how="inner")
    T = ext.dbx_targets()
    ydbx = hz.dbx_targets()["yoy"]["rel"] if hasattr(hz, "dbx_targets") else T["yoy"]["rel"]
    panel, dbx, horizon = [], [], []
    for (fam, var), _ in fc.groupby(["family", "variant"]):
        best = None
        for target in ext.TARGETS:
            for lead in ext.LEADS:
                r = ext.panel_test(ext.panel_rows(fc, fam, var, lead, target))
                if r:
                    row = {"family": fam, "variant": var, "lead": lead, "target": target, **r}
                    panel.append(row)
        # 4-quarter test: one spec per family-variant, as in step3_candidates.md section 12
        tgt = tg[["entity", "quarter_end", "rel_rev_yoy_log"]].dropna().rename(columns={"rel_rev_yoy_log": "y"})
        x = fc[(fc.family == fam) & (fc.variant == var)][["entity", "quarter_end", "yoy_log"]].dropna().rename(columns={"yoy_log": "x"})
        r = hz.panel_test(hz.horizon_rows(tgt, x)) or {"n_forecasts": 0, "passes": False}
        xd = feat[(feat.family == fam) & (feat.variant == var) & (feat.entity == "DBX")].set_index("quarter_end").yoy_log.dropna()
        d = hz.dbx_test(ydbx, xd)
        horizon.append({"family": fam, "variant": var, **r, **d})
    P = pd.DataFrame(panel)
    if not P.empty:
        choice = P[P.passes].sort_values("ratio").groupby(["family", "variant", "target"]).head(1)
        for ch in choice.itertuples():
            fcol = ext.TARGETS[ch.target][0]
            f = feat[(feat.family == ch.family) & (feat.variant == ch.variant) & (feat.entity == "DBX")][["quarter_end", fcol]].dropna()
            f["quarter_end"] = ext._shift_date(f["quarter_end"], int(ch.lead))
            x = f.set_index("quarter_end")[fcol]
            hist = int(x[x.index <= LAST_TARGET].notna().sum())
            r = ext.dbx_confirm(x, T[ch.target]["rel"])
            dbx.append({"family": ch.family, "variant": ch.variant, "lead": ch.lead, "target": ch.target,
                        "panel_ratio": ch.ratio, "panel_comps_better": f"{ch.comps_better} of {ch.n_comps_tested}",
                        "history_quarters": hist, **r,
                        "passes_dbx": bool(r["dbx_tests"] and r["dbx_share_improved"] >= ext.DBX_SHARE and hist >= 12)})
    return panel, dbx, horizon


def main() -> None:
    ev = load_events()
    dates = comp_dates()
    k = kpis()
    a, feats = [], []
    for src, e in ev.items():
        gr = build_groups(e, dates)
        gr.to_csv(S3B / f"groups_{src}.csv", index=False)
        a += test_4a(gr, k, src)
        feats.append(features(gr, src))
    A = pd.DataFrame(a)
    A.to_csv(S3B / "validate_4a.csv", index=False)
    feat = pd.concat(feats, ignore_index=True)
    feat.to_csv(S3B / "customer_features.csv", index=False)
    panel, dbx, horizon = test_4b(feat)
    P, D, H = pd.DataFrame(panel), pd.DataFrame(dbx), pd.DataFrame(horizon)
    P.to_csv(S3B / "validate_4b_panel.csv", index=False)
    D.to_csv(S3B / "validate_4b_dbx.csv", index=False)
    H.to_csv(S3B / "validate_4b_horizon.csv", index=False)
    summary = {"tests_4a": int(len(A)), "passes_4a": A[A.passes].pair.radd(A[A.passes].source + ": ").tolist() if len(A) else [],
               "panel_tests": int(len(P)), "panel_passes": int(P.passes.sum()) if len(P) else 0,
               "dbx_tests": int(len(D)), "dbx_passes": D[D.passes_dbx].apply(lambda r: f"{r.family}/{r.variant}/lead{r.lead}/{r.target}", axis=1).tolist() if len(D) else [],
               "horizon_tests": int((H.n_forecasts > 0).sum()) if len(H) else 0,
               "horizon_passes": H[H.passes].apply(lambda r: f"{r.family}/{r.variant}", axis=1).tolist() if len(H) else []}
    (S3B / "validate_summary.json").write_text(json.dumps(summary, indent=2))
    print(A.round(3).to_string())
    if len(P):
        print(P[["family", "variant", "lead", "target", "n_forecasts", "ratio", "comps_better", "n_comps_tested", "passes"]].round(3).to_string())
    print(D.round(3).to_string() if len(D) else "no Databricks confirmations")
    if len(H):
        print(H[[c for c in ["family", "variant", "n_forecasts", "ratio", "comps_better", "n_comps_tested", "passes", "dbx_tests", "dbx_share_improved"] if c in H]].round(3).to_string())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

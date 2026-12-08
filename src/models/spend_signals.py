"""Step 5 of the revised plan: alternative data closer to spend, with a power gate first
(design: research/rebuild_log.md, step 5).

Outputs (data/processed/step5/): spend_power_gate.csv, spend_augmented.csv (only for sources that pass the gate),
price_history_index.csv.

Usage: uv run python -m src.models.spend_signals
"""
import json

import numpy as np
import pandas as pd

from src.models import direction_contest as C
from src.models import forecast as F
from src.models import phase0_tests as P0

S5 = F.S5
ROOT = F.PROCESSED.parents[1]


def required_r(n: int) -> float:
    return float(np.tanh(2.80 / np.sqrt(n - 3)))


def signals(d: pd.DataFrame):
    """Per calendar quarter: Snowflake YoY and the leave-one-out median YoY of the reference class (per company)."""
    w = d.pivot_table(index="cq", columns="ticker", values="yoy")
    loo, allm, _ = C.peer_series(d)
    return w["SNOW"], loo, allm


def main() -> None:
    d = C.panel()
    cases = pd.read_csv(C.RC / "cases.csv")
    cases = cases[(cases.model == "C2") & (cases.h == 1)].dropna(subset=["resid"]).copy()
    cases["o"] = cases.origin.map(lambda s: pd.Period(s, freq="Q"))
    snow, loo, allm = signals(d)
    cases["d_snow"] = [snow.get(o + 1, np.nan) - snow.get(o, np.nan) if t != "SNOW" else np.nan for t, o in zip(cases.ticker, cases.o)]
    cases["d_market"] = [loo[t].get(o + 1, np.nan) - loo[t].get(o, np.nan) for t, o in zip(cases.ticker, cases.o)]

    # Databricks C2 one-quarter backtest (median draw) and signal availability
    _, pairs = C.refclass_cases(d)
    dc = [c for c in C.dbx(pairs, allm) if c["h"] == 1]
    cq = lambda t: (pd.Timestamp(t) - pd.Timedelta(days=45)).to_period("Q")
    dbx = pd.DataFrame([{"origin": c["origin"], "resid": float(np.median(c["actual"] - c["C2"])),
                         "d_snow": snow.get(cq(c["origin"]) + 1, np.nan) - snow.get(cq(c["origin"]), np.nan),
                         "d_market": allm.get(cq(c["origin"]) + 1, np.nan) - allm.get(cq(c["origin"]), np.nan)} for c in dc])
    rows = []
    for sig, label in (("d_snow", "Snowflake panel: change in Snowflake's YoY growth in the target quarter"),
                       ("d_market", "Hyperscaler / market spend proxy: change in the reference class's median YoY in the target quarter")):
        rc = cases.dropna(subset=[sig])
        r_pl = float(np.corrcoef(rc.resid, rc[sig])[0, 1])
        db = dbx.dropna(subset=[sig])
        n = len(db)
        r_db = float(np.corrcoef(db.resid, db[sig])[0, 1]) if n >= 4 else np.nan
        req = required_r(n)
        rows.append({"id": sig, "source": label, "refclass_cases": len(rc), "plausible_r_refclass": r_pl, "dbx_origins": n,
                     "required_r_80pct_power": req, "passes_gate": bool(abs(r_pl) >= req), "dbx_r_for_reference": r_db,
                     "n_needed_for_plausible_r": int(np.ceil((2.80 / np.arctanh(abs(r_pl))) ** 2 + 3)) if r_pl else None})
    gate = pd.DataFrame(rows)
    gate.to_csv(S5 / "spend_power_gate.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    print(gate.round(3).to_string())

    # augmented test only for sources that pass the gate
    aug = []
    for g in gate[gate.passes_gate].itertuples():
        cs = sorted(dc, key=lambda c: c["origin"])
        A, base, var = [], [], []
        for c in cs:
            o = cq(c["origin"])
            x = snow.get(o + 1, np.nan) - snow.get(o, np.nan) if g.id == "d_snow" else allm.get(o + 1, np.nan) - allm.get(o, np.nan)
            tr = cases[(cases.o + 1 <= o)].dropna(subset=[g.id])
            if np.isnan(x) or len(tr) < 30:
                continue
            b = np.polyfit(tr[g.id], tr.resid, 1)
            A.append(c["actual"]); base.append(c["C2"]); var.append(c["C2"] + b[1] + b[0] * x)
        A, base, var = map(np.array, (A, base, var))
        Dm = 100 * (np.abs(A - base) - np.abs(A - var))
        res = np.array([P0.dm(Dm[:, j], 1) for j in range(Dm.shape[1])])
        jm = int(np.argsort(Dm.mean(axis=0))[Dm.shape[1] // 2])
        imp = float(np.mean(np.abs(A - var).mean(axis=0) < np.abs(A - base).mean(axis=0)))
        aug.append({"id": g.id, "origins": len(A), "mae_c2_pp": 100 * float(np.median(np.abs(A - base).mean(axis=0))),
                    "mae_variant_pp": 100 * float(np.median(np.abs(A - var).mean(axis=0))), "share_draws_improved_pct": 100 * imp,
                    "dm_p": float(res[jm, 1]), "replaces_c2": bool(res[jm, 1] < 0.05 and imp >= 0.70)})
    pd.DataFrame(aug, columns=["id", "origins", "mae_c2_pp", "mae_variant_pp", "share_draws_improved_pct", "dm_p", "replaces_c2"]).to_csv(
        S5 / "spend_augmented.csv", index=False, float_format="%.4f")
    print(pd.DataFrame(aug))

    # price versus volume: per-DBU list prices of the main compute types, Premium tier, by capture date
    p = pd.read_csv(ROOT / "research" / "pricing_history.csv")
    p["date"] = p.capture_date.str[:10]
    main_types = {"Jobs Compute": ["Jobs Compute", "Jobs Compute / Jobs Compute Photon"],
                  "All-Purpose Compute": ["All-Purpose Compute", "All-Purpose Compute / Photon"],
                  "SQL Serverless": ["SQL Serverless"], "Jobs Serverless": ["Jobs Serverless"]}
    out = []
    for name, types in main_types.items():
        x = p[(p.tier == "Premium") & p.compute_type.isin(types)]
        for (cloud, date), g in x.groupby(["cloud", "date"]):
            out.append({"id": f"{name}-{cloud}-{date}", "compute": name, "cloud": cloud, "date": date, "price_usd_per_dbu": float(g.price_usd_per_dbu.median()),
                        "source_url": g.source_url.iloc[0]})
    pi = pd.DataFrame(out).sort_values(["compute", "cloud", "date"])
    pi.to_csv(S5 / "price_history_index.csv", index=False)
    s = pi.groupby(["compute", "cloud"]).agg(first=("date", "first"), last=("date", "last"), p_first=("price_usd_per_dbu", "first"),
                                             p_last=("price_usd_per_dbu", "last"), changes=("price_usd_per_dbu", lambda v: int((v.diff().fillna(0) != 0).sum())))
    print(s.to_string())


if __name__ == "__main__":
    main()

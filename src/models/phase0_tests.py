"""Phase 0.3: effective sample size and Diebold-Mariano tests of B1 against the other models.

Design registered in research/phase0_tests.md (commit 7c92844) before this was run.

Outputs: data/processed/step5/dm_tests.csv (one row per sample, horizon, comparison, loss and subsample)
and data/processed/step5/effective_sample.csv (one row per sample and horizon, B1 vs M1).

Usage: uv run python -m src.models.phase0_tests
"""
import numpy as np
import pandas as pd
from scipy import stats

from src.models import forecast as F
from src.models import forecast_diagnostics as D

S5 = F.S5
OTHERS = ("M1", "B2", "B3")
LOSSES = {"abs": np.abs, "sq": np.square}


def acf(x, k):
    x = np.asarray(x, float) - np.mean(x)
    return float(np.sum(x[k:] * x[:-k]) / np.sum(x * x)) if len(x) > k and np.sum(x * x) > 0 else 0.0


def dm(d, h):
    """Diebold-Mariano with Newey-West variance (lag h-1) and the Harvey-Leybourne-Newbold correction."""
    d = np.asarray(d, float)
    n = len(d)
    g0 = np.var(d)
    var = g0 + 2 * sum((1 - k / h) * acf(d, k) * g0 for k in range(1, h))
    if var <= 0:
        var = g0
    stat = d.mean() / np.sqrt(var / n)
    hln = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    t = stat * hln
    return t, float(2 * stats.t.sf(abs(t), n - 1)), n


def ttest(d):
    d = np.asarray(d, float)
    n = len(d)
    t = d.mean() / (d.std(ddof=1) / np.sqrt(n))
    return t, float(2 * stats.t.sf(abs(t), n - 1)), n


def n_eff_serial(d, h):
    L = h - 1
    s = sum((1 - k / (L + 1)) * max(acf(d, k), 0.0) for k in range(1, L + 1))
    return len(d) / (1 + 2 * s)


def icc(df):
    """One-way ANOVA intraclass correlation of d within dates, floored at 0; also mean group size."""
    g = df.groupby("date").d
    k = g.size()
    k = k[k >= 2]
    sub = df[df.date.isin(k.index)]
    g = sub.groupby("date").d
    N, a = len(sub), len(k)
    m0 = (N - (k ** 2).sum() / N) / (a - 1)
    msb = (g.size() * (g.mean() - sub.d.mean()) ** 2).sum() / (a - 1)
    msw = ((sub.d - g.transform("mean")) ** 2).sum() / (N - a)
    rho = (msb - msw) / (msb + (m0 - 1) * msw)
    return max(float(rho), 0.0), float(df.groupby("date").size().mean())


def comps():
    c = pd.read_csv(S5 / "backtest_cases.csv", parse_dates=["origin"])
    c = c[c.h.isin(F.HORIZONS)]
    c["date"] = c.origin.dt.to_period("Q")
    w = c.pivot_table(index=["entity", "origin", "date", "h"], columns="model", values="resid").reset_index()
    rows, eff = [], []
    for h in F.HORIZONS:
        x = w[w.h == h]
        for o in OTHERS:
            for ln, f in LOSSES.items():
                sc = 100 if ln == "abs" else 1e4
                x = x.assign(d=sc * (f(x.B1) - f(x[o])))
                s = x.groupby("date").d.mean().sort_index()
                t, p, n = dm(s.values, h)
                rows.append({"sample": "comps", "h": h, "vs": o, "loss": ln, "subsample": "all dates (HAC)", "n": n, "cases": len(x),
                             "mean_d": s.mean(), "stat": t, "p": p, "p_share_draws_lt05": np.nan})
                if h == 2:
                    for j in (0, 1):
                        t, p, n = ttest(s.values[j::2])
                        rows.append({"sample": "comps", "h": h, "vs": o, "loss": ln, "subsample": f"non-overlapping {'odd' if j else 'even'}",
                                     "n": n, "cases": np.nan, "mean_d": s.values[j::2].mean(), "stat": t, "p": p, "p_share_draws_lt05": np.nan})
                if o == "M1" and ln == "abs":
                    rho, m = icc(x)
                    de = 1 + (m - 1) * rho
                    ne_serial = n_eff_serial(s.values, h)
                    sd = s.std(ddof=1)
                    eff.append({"sample": "comps", "h": h, "cases": len(x), "dates": len(s), "mean_per_date": m, "icc": rho,
                                "design_effect": de, "n_eff_cases": len(x) / de, "n_eff_dates": ne_serial,
                                "mean_d_pp": s.mean(), "sd_d_pp": sd, "mde_pp": 2.80 * sd / np.sqrt(ne_serial),
                                "n_needed": (2.80 * sd / abs(s.mean())) ** 2 if s.mean() else np.inf})
    return rows, eff


def databricks():
    p = F.comps_panel()
    rr = F.dbx_inputs()
    pairs = F.m1_pairs(p, F.HORIZONS + F.EXTRA_H)
    qe = [t for t in rr.index if t.month in (1, 4, 7, 10)] + [pd.Timestamp("2026-10-31")]
    peer = F.peer_growth_at(sorted(set(qe)))
    dc = D.dbx_cases(rr, pairs, peer)
    rows, eff = [], []
    for h in F.HORIZONS:
        cs = sorted([c for c in dc if c["h"] == h], key=lambda c: c["origin"])
        A = np.array([c["actual"] for c in cs])                     # origins x draws
        for o in OTHERS:
            for ln, f in LOSSES.items():
                sc = 100 if ln == "abs" else 1e4
                Dm = sc * (f(A - np.array([c["B1"] for c in cs])) - f(A - np.array([c[o] for c in cs])))
                res = np.array([dm(Dm[:, j], h) for j in range(Dm.shape[1])])
                med = Dm.mean(axis=0)
                jm = int(np.argsort(med)[len(med) // 2])                   # median draw by mean d
                rows.append({"sample": "databricks", "h": h, "vs": o, "loss": ln, "subsample": "all origins (HAC)", "n": len(cs), "cases": len(cs),
                             "mean_d": float(np.median(med)), "stat": float(res[jm, 0]), "p": float(res[jm, 1]),
                             "p_share_draws_lt05": float(np.mean(res[:, 1] < 0.05))})
                if h == 2:
                    for k in (0, 1):
                        r2 = np.array([ttest(Dm[k::2, j]) for j in range(Dm.shape[1])])
                        rows.append({"sample": "databricks", "h": h, "vs": o, "loss": ln, "subsample": f"non-overlapping {'odd' if k else 'even'}",
                                     "n": len(Dm[k::2]), "cases": np.nan, "mean_d": float(np.median(Dm[k::2].mean(axis=0))),
                                     "stat": float(r2[jm, 0]), "p": float(r2[jm, 1]), "p_share_draws_lt05": float(np.mean(r2[:, 1] < 0.05))})
                if o == "M1" and ln == "abs":
                    s = Dm[:, jm]
                    ne = n_eff_serial(s, h)
                    sd = s.std(ddof=1)
                    eff.append({"sample": "databricks", "h": h, "cases": len(s), "dates": len(s), "mean_per_date": 1.0, "icc": np.nan,
                                "design_effect": 1.0, "n_eff_cases": len(s), "n_eff_dates": ne, "mean_d_pp": s.mean(), "sd_d_pp": sd,
                                "mde_pp": 2.80 * sd / np.sqrt(ne), "n_needed": (2.80 * sd / abs(s.mean())) ** 2})
    return rows, eff


def main() -> None:
    r1, e1 = comps()
    r2, e2 = databricks()
    t = pd.DataFrame(r1 + r2)
    t.insert(0, "id", t["sample"] + "-h" + t.h.astype(str) + "-" + t.vs + "-" + t.loss + "-" + t.subsample.str.split().str[-1].str.strip("()"))
    t.to_csv(S5 / "dm_tests.csv", index=False, float_format="%.4f")
    e = pd.DataFrame(e1 + e2)
    e.insert(0, "id", e["sample"] + "-h" + e.h.astype(str))
    e.to_csv(S5 / "effective_sample.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 220)
    print(t.round(3).to_string())
    print(e.round(3).to_string())


if __name__ == "__main__":
    main()

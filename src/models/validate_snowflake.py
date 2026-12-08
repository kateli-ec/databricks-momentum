"""Test the reconstruction method on Snowflake, where the truth is known.

Snowflake's quarterly revenue (SEC 10-Q/10-K, data/processed/comps_revenue_quarterly.csv) is degraded
into Databricks-style disclosures: same cadence (the fiscal quarters Databricks disclosed), same
wording types (floors, approximate figures, YoY floors, fiscal-year revenue) and the same coarseness
(each floor is rounded down to the granularity of the matching Databricks figure, e.g. $4.8B -> $0.1B,
$7B -> $0.5B; YoY floors to 5 points). This is a deterministic transformation of reported numbers,
not simulated data. The method is then judged on every Snowflake quarter it did not see.

Also reports a naive baseline: log-linear interpolation through the disclosed values taken as points
(what a simple densified series does).

Usage: uv run python -m src.models.validate_snowflake
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.models import reconstruct as rc

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed" / "step2"

# Databricks' disclosure pattern mapped to Snowflake's quarter-ends (both fiscal years end Jan 31).
# (snowflake period_end, kind, databricks value used to set granularity, has_yoy)
PATTERN = [
    ("2019-10-31", "approx", 200, False),
    ("2020-10-31", "floor", 350, False),
    ("2021-01-31", "approx", 425, True),
    ("2021-07-31", "approx", 600, True),
    ("2022-01-31", "floor", 800, True),
    ("2022-07-31", "floor", 1000, True),
    ("2023-07-31", "floor", 1500, True),
    ("2025-07-31", "floor", 4000, True),
    ("2025-10-31", "floor", 4800, True),
    ("2026-01-31", "floor", 5400, True),
    ("2026-07-31", "floor", 7000, True),
]
FY = [("2023-01-31", "exact"), ("2024-01-31", "floor"), ("2025-01-31", "exact")]  # FY23-FY25 as for Databricks


def granularity(v: float) -> int:
    for g in (500, 100, 50, 25):
        if v % g == 0:
            return g
    return 25


def headroom_for(value: float, gran: float) -> float:
    """Headroom scale for a floor stated at granularity `gran`: the true value lies in [X, X + gran),
    so the log headroom is up to gran/X. A half-normal with scale 0.6*gran/X has its mean near the
    middle of that range. Minimum 2% (milestones are often announced a little after crossing)."""
    return max(0.02, 0.6 * gran / value)


def snowflake_truth() -> pd.DataFrame:
    c = pd.read_csv(ROOT / "data" / "processed" / "comps_revenue_quarterly.csv", parse_dates=["end"])
    s = c[c.ticker == "SNOW"][["end", "revenue", "run_rate_usd_m", "yoy_pct"]].sort_values("end").reset_index(drop=True)
    return s


def degrade(truth: pd.DataFrame, upto: str | None = None) -> pd.DataFrame:
    rows = []
    t = truth.set_index("end")
    for pe, kind, dbv, has_yoy in PATTERN:
        pe = pd.Timestamp(pe)
        if upto and pe > pd.Timestamp(upto):
            continue
        rr, yoy = t.loc[pe, "run_rate_usd_m"], t.loc[pe, "yoy_pct"]
        g = granularity(dbv)
        val = np.floor(rr / g) * g if kind == "floor" else np.round(rr / g) * g
        sd = (g / 2) / rr / np.sqrt(3) + 0.01 if kind == "approx" else np.nan  # rounding + definitional
        rows.append({"date": pe, "kind": kind, "value": float(val), "sd": sd, "fy_start": pd.NaT,
                     "headroom": headroom_for(val, g) if kind == "floor" else np.nan})
        if has_yoy and not pd.isna(yoy):
            yv = float(np.floor(yoy / 5) * 5)
            rows.append({"date": pe, "kind": "yoy_floor", "value": yv, "sd": np.nan, "fy_start": pd.NaT,
                         "headroom": headroom_for(100 + yv, 5)})
    for fe, kind in FY:
        fe = pd.Timestamp(fe)
        if upto and fe > pd.Timestamp(upto):
            continue
        q = t.loc[(t.index > fe - pd.DateOffset(years=1)) & (t.index <= fe), "revenue"]
        assert len(q) == 4, fe
        rev = q.sum() / 1e6
        val = np.round(rev / 100) * 100 if kind == "exact" else np.floor(rev / 100) * 100
        sd = 0.02 if kind == "exact" else 0.03
        rows.append({"date": fe, "kind": "fy_revenue", "value": float(val), "sd": sd, "headroom": np.nan,
                     "fy_start": fe - pd.DateOffset(years=1) + pd.offsets.MonthEnd(1)})
    return pd.DataFrame(rows)


def naive(obs: pd.DataFrame, dates: pd.Series) -> np.ndarray:
    lv = obs[obs.kind.isin(["floor", "approx"])].sort_values("date")
    x = lv.date.map(pd.Timestamp.toordinal).values
    return np.exp(np.interp(dates.map(pd.Timestamp.toordinal).values, x, np.log(lv.value.values)))


def score(truth: pd.DataFrame, est: pd.DataFrame, label: str) -> dict:
    m = truth.merge(est, left_on="end", right_on="date")
    m["nn_true"] = m.run_rate_usd_m.diff()
    m["nn_est"] = m.p50.diff()
    m["yoy_est"] = (m.p50 / m.p50.shift(4) - 1) * 100  # quarterly grid assumed contiguous below
    ok = m.dropna(subset=["nn_true"])
    res = {
        "label": label,
        "n_quarters": int(len(m)),
        "level_mape_pct": float((abs(m.p50 / m.run_rate_usd_m - 1)).mean() * 100),
        "net_new_mae_usd_m": float(abs(ok.nn_est - ok.nn_true).mean()),
        "net_new_mean_true_usd_m": float(ok.nn_true.abs().mean()),
    }
    if "p10" in m:
        res["coverage_80_pct"] = float(((m.run_rate_usd_m >= m.p10) & (m.run_rate_usd_m <= m.p90)).mean() * 100)
    return res, m


def run(definition="quarter", headroom=0.04, upto=None, draws=1000, tune=1500):
    truth = snowflake_truth()
    obs = degrade(truth, upto)
    grid = rc.month_grid("2019-01-31", "2026-10-31")
    model = rc.build_model(obs, grid, definition=definition, headroom=headroom, start_level_usd_m=200)
    idata = rc.fit(model, draws=draws, tune=tune)
    est = rc.summarise(idata, grid)
    return truth, obs, idata, est


if __name__ == "__main__":
    import arviz as az
    OUT.mkdir(parents=True, exist_ok=True)
    truth, obs, idata, est = run()
    rhat = float(az.summary(idata, var_names=["sigma_g", "g0", "l0", "eps"])["r_hat"].max())
    div = int(idata.sample_stats.diverging.sum())
    q = truth[(truth.end >= "2020-04-30") & (truth.end <= "2026-07-31")]
    r_model, m_model = score(q, est, "reconstruction")
    nv = pd.DataFrame({"date": q.end.values, "p50": naive(obs, q.end)})
    r_naive, _ = score(q, nv, "naive interpolation of disclosed values")
    # out-of-sample nowcast: Oct 2026 quarter, not disclosed in the pattern
    nc = est[est.date == "2026-10-31"].iloc[0]
    act = truth[truth.end == "2026-10-31"].run_rate_usd_m.iloc[0]
    nowcast = {"quarter": "2026-10-31", "p10": nc.p10, "p50": nc.p50, "p90": nc.p90, "actual": act,
               "error_pct": (nc.p50 / act - 1) * 100}
    obs.to_csv(OUT / "snowflake_degraded_disclosures.csv", index=False, date_format="%Y-%m-%d")
    m_model.to_csv(OUT / "snowflake_validation_quarters.csv", index=False, date_format="%Y-%m-%d", float_format="%.2f")
    summary = {"model": r_model, "naive": r_naive, "nowcast_trend_only": nowcast, "rhat_max": rhat, "divergences": div}
    (OUT / "snowflake_validation.json").write_text(json.dumps(summary, indent=2, default=float))
    print(json.dumps(summary, indent=2, default=float))

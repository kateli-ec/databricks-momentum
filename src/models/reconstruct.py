"""Reconstruct a monthly run-rate path from sparse, bounded disclosures.

The state is log annualised revenue at each month-end, following a smooth local linear trend:
monthly log growth g_t (constant within a calendar quarter) is a random walk across quarters, level_t = level_{t-1} + g_t. Observations never enter as
exact points; each carries the uncertainty its wording implies:

- floor   ("surpassed $4.8B"): true value >= X, with headroom above X. Likelihood is a skew-normal:
           a half-normal headroom (scale `headroom`) convolved with normal definitional noise.
- approx  ("about $425M", "$6.9B"): normal around X in logs (scale `approx_sd`).
- exact   (rounded figures such as "$2.6B revenue"): normal with the rounding error as scale.
- yoy_floor (">55% YoY"): the same skew-normal, on log(run-rate_t / run-rate_{t-12}).
- fy_revenue: recognised revenue for a fiscal year must equal the sum of monthly revenue over its
           12 months (monthly revenue = average run-rate in the month / 12).

`definition` sets what a disclosed run-rate measures: "month" = annualised revenue of the latest
month; "quarter" = latest quarter x 4 (the average of the three months). Snowflake-style revenue
run-rates are "quarter". Which one fits Databricks' audited fiscal-year revenue is an empirical test.

The module is generic so the same code runs on Databricks and on the Snowflake validation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pymc as pm
import pytensor.tensor as pt

# observation kinds
LEVEL_KINDS = {"floor", "approx", "exact"}


def month_grid(start: str, end: str) -> pd.DatetimeIndex:
    return pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq="ME")


def frac_index(grid: pd.DatetimeIndex, d: pd.Timestamp) -> float:
    """Fractional month index of date d on the month-end grid (linear in days between month-ends)."""
    d = pd.Timestamp(d)
    i = grid.searchsorted(d)
    if i == 0:
        return 0.0
    if i >= len(grid):
        return float(len(grid) - 1)
    a, b = grid[i - 1], grid[i]
    return (i - 1) + (d - a).days / (b - a).days


def build_model(obs: pd.DataFrame, grid: pd.DatetimeIndex, definition: str = "quarter",
                headroom: float = 0.04, noise_sd: float = 0.01, approx_sd: float = 0.03,
                yoy_headroom: float = 0.03, irregular_sd: float = 0.02, start_level_usd_m: float = 150.0,
                start_growth: float = 0.05) -> pm.Model:
    """obs columns: date, kind (floor|approx|exact|yoy_floor|fy_revenue), value (USD m, or % for yoy),
    fy_start (for fy_revenue: first month-end of the fiscal year), sd (optional override, log scale),
    headroom (optional per-row override of the floor headroom scale, log scale).

    irregular_sd: quarter-to-quarter deviation of actual revenue from the smooth trend (log scale),
    shared by the months of one fiscal quarter. Fixed, not estimated: sparse disclosures cannot
    identify it. Set from public comps (see DECISIONS.md)."""
    T = len(grid)
    with pm.Model() as m:
        # monthly log growth is constant within a calendar quarter and follows a random walk across
        # quarters (fewer, better-identified parameters than a monthly integrated random walk)
        qid = np.array([(d.year * 12 + d.month - 2) // 3 for d in grid])  # fiscal quarters (Feb-Apr, ...)
        qid = qid - qid[0]
        nq = int(qid[-1]) + 1
        sigma_g = pm.LogNormal("sigma_g", np.log(0.006), 0.5)
        g0 = pm.Normal("g0", start_growth, 0.03)
        eps = pm.Normal("eps", 0.0, 1.0, shape=nq - 1)
        gq = pt.concatenate([pt.stack([g0]), g0 + pt.cumsum(sigma_g * eps)])
        g = gq[qid]
        l0 = pm.Normal("l0", np.log(start_level_usd_m), 0.5)
        level = l0 + pt.cumsum(g) - g[0]  # log run-rate (instantaneous, annualised) at month-ends
        pm.Deterministic("level", level)
        pm.Deterministic("growth", g)

        u = pm.Normal("u", 0.0, 1.0, shape=nq) * irregular_sd
        inst_trend = pt.exp(level)
        inst = pt.exp(level + u[qid])
        # average annualised revenue within month t ~ mean of month-ends t-1 and t
        mavg = pt.concatenate([inst[:1], (inst[1:] + inst[:-1]) / 2])
        pm.Deterministic("month_avg", pt.log(mavg))
        if definition == "quarter":
            q = pt.concatenate([mavg[:2], (mavg[2:] + mavg[1:-1] + mavg[:-2]) / 3])
            disclosed = pt.log(q)
        elif definition == "month":
            disclosed = pt.log(mavg)
        else:
            raise ValueError(definition)
        pm.Deterministic("disclosed", disclosed)
        mt = pt.concatenate([inst_trend[:1], (inst_trend[1:] + inst_trend[:-1]) / 2])
        trend = pt.log(pt.concatenate([mt[:2], (mt[2:] + mt[1:-1] + mt[:-2]) / 3])) if definition == "quarter" else pt.log(mt)
        pm.Deterministic("trend", trend)

        def at(x, d):
            fi = frac_index(grid, d)
            lo = int(np.floor(fi)); hi = min(lo + 1, T - 1); w = fi - lo
            return x[lo] * (1 - w) + x[hi] * w

        def skew(diff, h):
            sc = float(np.sqrt(h ** 2 + noise_sd ** 2))
            return pm.logp(pm.SkewNormal.dist(mu=0.0, sigma=sc, alpha=h / noise_sd), diff)

        def fy_sum(start, end):
            s_ = grid.searchsorted(pd.Timestamp(start))
            e_ = grid.searchsorted(pd.Timestamp(end))
            assert e_ - s_ == 11, (start, end)
            return pt.sum(mavg[s_:e_ + 1]) / 12.0

        def opt(r, name):
            v = getattr(r, name, np.nan)
            return None if pd.isna(v) else float(v)

        terms = []
        for r in obs.itertuples():
            k = r.kind
            if k in ("fy_revenue", "fy_revenue_floor", "fy_growth_floor"):
                fy = fy_sum(r.fy_start, r.date)
                if k == "fy_growth_floor":
                    prev = fy_sum(pd.Timestamp(r.fy_start) - pd.DateOffset(years=1) + pd.offsets.MonthEnd(0),
                                  pd.Timestamp(r.date) - pd.DateOffset(years=1) + pd.offsets.MonthEnd(0))
                    terms.append(skew(pt.log(fy) - pt.log(prev) - np.log1p(r.value / 100), opt(r, "headroom") or yoy_headroom))
                elif k == "fy_revenue_floor":
                    terms.append(skew(pt.log(fy) - np.log(r.value), opt(r, "headroom") or headroom))
                else:
                    terms.append(pm.logp(pm.Normal.dist(0.0, opt(r, "sd") or 0.02), pt.log(fy) - np.log(r.value)))
                continue
            if k in ("yoy_floor", "yoy_approx"):
                d = pd.Timestamp(r.date)
                diff = at(disclosed, d) - at(disclosed, d - pd.DateOffset(years=1)) - np.log1p(r.value / 100)
                h = opt(r, "headroom") or yoy_headroom
            else:
                diff = at(disclosed, r.date) - np.log(r.value)
                h = opt(r, "headroom") or headroom
            if k in ("floor", "yoy_floor"):
                terms.append(skew(diff, h))
            elif k in ("approx", "exact", "yoy_approx"):
                terms.append(pm.logp(pm.Normal.dist(0.0, opt(r, "sd") or approx_sd), diff))
            else:
                raise ValueError(k)
        pm.Potential("obs", pt.sum(pt.stack(terms)))
    return m


def fit(model: pm.Model, draws: int = 1000, tune: int = 1500, chains: int = 4, seed: int = 7,
        target_accept: float = 0.97):
    with model:
        idata = pm.sample(draws=draws, tune=tune, chains=chains, target_accept=target_accept, random_seed=seed,
                          progressbar=False, compute_convergence_checks=True)
    return idata


def summarise(idata, grid: pd.DatetimeIndex, var: str = "disclosed", probs=(0.1, 0.5, 0.9)) -> pd.DataFrame:
    x = np.exp(idata.posterior[var].stack(s=("chain", "draw")).values)  # T x S
    out = pd.DataFrame({"date": grid})
    for p in probs:
        out[f"p{int(p * 100)}"] = np.quantile(x, p, axis=1)
    out["mean"] = x.mean(axis=1)
    return out


def draws(idata, var: str = "disclosed") -> np.ndarray:
    return np.exp(idata.posterior[var].stack(s=("chain", "draw")).values)

import numpy as np
import pandas as pd

from src.models import phase0_tests as P


def test_dm_detects_clear_gain_and_not_noise():
    rng = np.random.default_rng(0)
    assert P.dm(rng.normal(1.0, 1.0, 40), 1)[1] < 0.001
    assert P.dm(rng.normal(0.0, 1.0, 40), 2)[1] > 0.01


def test_effective_sample_never_exceeds_cases():
    e = pd.read_csv(P.S5 / "effective_sample.csv")
    assert (e.n_eff_dates <= e.dates + 1e-9).all()
    assert (e.n_eff_cases <= e.cases + 1e-9).all()


def test_registered_comparisons_present():
    t = pd.read_csv(P.S5 / "dm_tests.csv")
    for s in ("comps", "databricks"):
        for h in (1, 2):
            assert ((t["sample"] == s) & (t.h == h) & (t.vs == "M1") & (t.loss == "abs")).any()


def test_scorecard_cdf_monotone_and_verdicts_ordered():
    from src.models import scorecard as S
    f = S.cdf_from_q({10: 8.0, 25: 8.3, 50: 8.6, 75: 8.9, 90: 9.1})
    xs = [7.0, 8.0, 8.45, 8.6, 9.1, 10.0]
    v = [f(x) for x in xs]
    assert all(a <= b for a, b in zip(v, v[1:])) and abs(f(8.6) - 0.5) < 1e-9
    g = pd.read_csv(S.S5 / "scorecard_grid.csv")
    assert g.verdict.iloc[0].startswith("Miss") and g.verdict.iloc[-1].startswith("Beat")
    assert (g.base_pct_rank.diff().dropna() >= 0).all()

import pandas as pd

from src.models import signal_rank as S


def test_ranking_tiers_follow_rule():
    r = pd.read_csv(S.S4 / "signal_ranking.csv")
    assert list(r["rank"]) == list(range(1, len(r) + 1))
    assert r.tier.is_monotonic_increasing
    t1 = r[r.tier == 1]
    assert t1.registered_pass.all() and (t1.sign_check == "Expected sign on comps and Databricks").all()


def test_augmented_variant_does_not_replace_c2_without_significance():
    a = pd.read_csv(S.S4 / "signal_augmented.csv")
    assert not (a.replaces_c2 & (a.dm_p >= 0.05)).any()

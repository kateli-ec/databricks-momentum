"""Step 3d: the screening applies the pre-registered rules and never sees the forecast quarter."""
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed" / "step3"


def test_target_stops_at_last_disclosed_quarter():
    t = pd.read_csv(P / "dbx_relative_target.csv", parse_dates=["quarter_end"])
    assert t.quarter_end.max() == pd.Timestamp("2026-07-31")  # Q3 FY27 is the forecast target, never fitted
    assert t.quarter_end.dt.month.isin([1, 4, 7, 10]).all()


def test_stage1_pass_rule():
    s = pd.read_csv(P / "screen_stage1.csv")
    expect = (s.n_comps >= 3) & (s.n_positive / s.n_comps >= 0.75)
    assert (s.passes == expect).all()


def test_stage1_choice_is_best_passing_pair_per_family_and_kind():
    s = pd.read_csv(P / "screen_stage1.csv")
    c = pd.read_csv(P / "screen_stage1_choice.csv")
    for r in c.itertuples():
        pool = s[(s.family == r.family) & (s.kind == r.kind) & s.passes]
        assert r.pooled_within_r == pool.pooled_within_r.max()


def test_stage2_pass_rule():
    s = pd.read_csv(P / "screen_stage2.csv")
    tested = s[s.n_test > 0]
    assert (tested.passes_fit == (tested.share_draws_improved >= 0.70)).all()
    assert (s[s.n_test == 0].passes_fit == False).all()  # noqa: E712
    assert (s.passes_history == (s.history_quarters >= 12)).all()

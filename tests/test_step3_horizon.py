"""Four-quarter-ahead test: rules applied as pre-registered (step3_candidates.md section 12)."""
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed" / "step3"


def _r():
    return pd.read_csv(P / "hz_panel.csv")


def test_comps_pass_rule():
    r = _r()
    t = r[r.n_forecasts > 0]
    expect = (t.ratio <= 0.98) & (t.comps_better / t.n_comps_tested >= 0.60) & (t.n_comps_tested >= 3)
    assert (t.passes == expect).all()


def test_no_target_after_forecast_date():
    t = _r().dropna(subset=["max_train_gap_days"])
    assert (t.max_train_gap_days <= 0).all()


def test_one_spec_per_family_from_stage1_choice():
    r = _r()
    assert r.family.is_unique
    ch = pd.read_csv(P / "screen_stage1_choice.csv")
    ch = ch[ch.kind == "relative"].set_index("family").variant
    for f in r.itertuples():
        if f.family in ch.index:
            assert f.variant == ch[f.family]


def test_labels_follow_rule():
    for f in _r().itertuples():
        if f.passes and f.passes_dbx is True:
            assert f.label.startswith("medium-term")
        elif f.passes:
            assert f.label.startswith("4-quarter evidence")
        else:
            assert f.label == "tracked, not predictive"

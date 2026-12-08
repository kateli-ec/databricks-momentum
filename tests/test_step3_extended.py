"""Step 3 extended protocol: rules applied as pre-registered (step3_candidates.md sections 10-11)."""
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed" / "step3"


def test_panel_pass_rule():
    p = pd.read_csv(P / "ext_panel.csv")
    expect = (p.ratio <= 0.98) & (p.comps_better / p.n_comps_tested >= 0.60) & (p.n_comps_tested >= 3)
    assert (p.passes == expect).all()


def test_choice_is_lowest_ratio_among_passes():
    p = pd.read_csv(P / "ext_panel.csv")
    c = pd.read_csv(P / "ext_choice.csv")
    for r in c.itertuples():
        pool = p[(p.family == r.family) & (p.kind == r.kind) & (p.target == r.target) & p.passes]
        assert r.ratio == pool.ratio.min()


def test_dbx_confirmation_rule():
    d = pd.read_csv(P / "ext_dbx.csv")
    tested = d[d.dbx_tests > 0]
    assert (tested.passes_dbx == ((tested.dbx_share_improved >= 0.50) & (tested.history_quarters >= 12))).all()


def test_composite_needs_two_members():
    for f in ["ext_composite_comps.csv", "ext_composite_dbx.csv"]:
        c = pd.read_csv(P / f)
        assert (c.n >= 2).all()


def test_qoq_target_present_for_comps():
    c = pd.read_csv(P / "features_quarterly_comps.csv")
    assert c.rel_rev_qoq_log.notna().sum() > 500

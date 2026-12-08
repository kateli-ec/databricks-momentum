import pandas as pd

from src.models import spend_signals as S


def test_required_r_matches_fisher_formula():
    assert abs(S.required_r(21) - 0.578) < 0.01


def test_gate_decisions_follow_rule():
    g = pd.read_csv(S.S5 / "spend_power_gate.csv")
    assert (g.passes_gate == (g.plausible_r_refclass.abs() >= g.required_r_80pct_power)).all()

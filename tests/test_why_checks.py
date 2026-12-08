import pandas as pd

from src.models import why_checks as W


def test_debates_point_to_existing_monitors():
    d = pd.read_csv(W.S5 / "debates.csv")
    m = set(pd.read_csv(W.S5 / "monitors.csv").id)
    for s in d.signposts:
        assert {x.strip() for x in s.split(";")} <= m


def test_growth_split_arithmetic():
    g = pd.read_csv(W.S5 / "why_growth_split.csv")
    assert ((g.implied_nrr_pct - (100 + g.base_yoy_pct - g.new_customer_points)).abs() < 1e-6).all()

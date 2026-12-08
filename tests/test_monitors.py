import pandas as pd

from src.models import monitors as M


def test_every_monitor_has_reading_threshold_and_as_of():
    m = pd.read_csv(M.S5 / "monitors.csv")
    assert m.id.is_unique and len(m) >= 10
    for c in ("reading", "bull_if", "bear_if", "as_of", "next_reading", "lean"):
        assert m[c].notna().all(), c

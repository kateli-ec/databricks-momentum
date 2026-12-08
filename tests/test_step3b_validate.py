import numpy as np
import pandas as pd

from src.models.customer_decomp import split
from src.models.customer_validate import build_groups, groups_at


def _ev(rows):
    return pd.DataFrame(rows, columns=["unit", "entity", "date"]).assign(date=lambda d: pd.to_datetime(d.date))


def test_groups_new_retained_lapsed_returned():
    ev = _ev([("a", "X", "2020-03-15"), ("a", "X", "2021-03-15"),   # retained at 2021-04-30
              ("b", "X", "2020-03-15"),                            # lapsed at 2021-04-30
              ("c", "X", "2018-03-15"), ("c", "X", "2021-02-10"),   # returned (seen before, not in prior window)
              ("d", "X", "2021-01-05")])                           # new
    g = groups_at(ev, "X", pd.Timestamp("2021-04-30"))
    assert (g["active"], g["new"], g["retained"], g["lapsed"], g["returned"]) == (3, 1, 1, 1, 1)
    assert g["retention_rate"] == 0.5


def test_window_excludes_events_after_quarter_end():
    ev = _ev([("a", "X", "2021-05-01")])
    assert groups_at(ev, "X", pd.Timestamp("2021-04-30"))["active"] == 0


def test_shares_use_all_entities_at_the_same_date():
    ev = _ev([("a", "X", "2019-01-10"), ("b", "Y", "2019-01-10"),
              ("a", "X", "2021-03-01"), ("c", "Y", "2021-03-01"), ("d", "Y", "2021-03-02")])
    g = build_groups(ev, {"X": ["2021-04-30"], "Y": ["2021-04-30"]}).set_index("entity")
    assert g.loc["X", "active_share"] == 1 / 3 and g.loc["Y", "new_share"] == 1.0


def test_split_floor_gives_ceiling_on_new_part():
    s = split(np.array([0.8, 0.9, 1.0]), 140, "floor")
    assert abs(s["existing_part"] - 0.4) < 1e-9 and s["new_bound"] == "ceiling" and abs(s["new_part_p50"] - 0.5) < 1e-9

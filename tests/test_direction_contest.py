import json

import numpy as np
import pandas as pd

from src.models import direction_contest as C


def test_nn_forecast_steady_net_new():
    # revenue rising by 10 every quarter: TTM net-new constant, so next net-new is 10 again
    R = {k: 100 + 10 * k for k in range(-8, 1)}
    R[-3] = 100 + 10 * -3
    assert abs(C.nn_forecast(R, 1) - np.log(110 / 70)) < 1e-12


def test_spike_guard_only_removed_oracle():
    d = pd.read_csv(C.RC / "dropped_spikes.csv")
    assert set(d.ticker) == {"ORCL"}


def test_decision_follows_registered_rule():
    dec = json.loads((C.RC / "contest_decision.json").read_text())
    dm = pd.read_csv(C.RC / "contest_dm.csv")
    sc = pd.read_csv(C.RC / "contest_scores.csv")
    assert dec == {**dec, **C.decide(sc, dm)}
    assert dec["refclass_companies"] >= 30

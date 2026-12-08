"""Step 5 checks: no look-ahead in the backtest, and coherent forecast outputs (research/step5_plan.md)."""
import json

import numpy as np
import pandas as pd
import pytest

from src.models import forecast as F

S5 = F.S5


def test_fit_ignores_pairs_after_cutoff():
    pairs = F.m1_pairs(F.comps_panel(), (1, 2))
    cutoff = pd.Timestamp("2023-07-31")
    before = F.fit_m1(pairs, cutoff, 1)
    late = pairs[pairs.target_date > cutoff].copy()
    late["y"] = late["y"] + 1.0  # change only data the fit must not see
    after = F.fit_m1(pd.concat([pairs[pairs.target_date <= cutoff], late]), cutoff, 1)
    assert before == pytest.approx(after)


def test_backtest_uses_only_past_targets():
    cases = pd.read_csv(S5 / "backtest_cases.csv", parse_dates=["origin"])
    pairs = F.m1_pairs(F.comps_panel(), (1, 2))
    # every M1 case can be reproduced from pairs with target dates on or before its origin
    r = cases[(cases.model == "M1") & (cases.h == 1)].iloc[len(cases[(cases.model == "M1") & (cases.h == 1)]) // 2]
    a, b = F.fit_m1(pairs, r.origin, 1)
    p = F.comps_panel()
    row = p[(p.entity == r.entity) & (p.quarter_end == r.origin)].iloc[0]
    nxt = p[(p.entity == r.entity) & (p.quarter_end == F.shift(r.origin, 1))].iloc[0]
    assert nxt.peer_rev_yoy_log + a + b * row.rel_rev_yoy_log == pytest.approx(r.forecast)


def test_same_cases_for_every_model():
    cases = pd.read_csv(S5 / "backtest_cases.csv")
    n = cases.groupby(["h", "model"]).size().unstack()
    assert (n.nunique(axis=1) == 1).all()


def test_forecast_outputs_coherent():
    fc = pd.read_csv(S5 / "forecast.csv")
    assert list(fc.fiscal_quarter) == ["Q3 FY27", "Q4 FY27", "Q2 FY28"]
    assert list(fc.status) == ["nowcast", "forecast", "extrapolation"]
    for col in ("rr", "yoy_pct", "net_new"):
        q = fc[[f"{col}_p{p}" for p in (10, 25, 50, 75, 90)]].values
        assert (np.diff(q, axis=1) >= 0).all()
    assert (fc.rr_p50.diff().dropna() > 0).all()
    s = json.loads((S5 / "summary.json").read_text())
    assert set(s["selection"]["registered"].values()) <= set(F.MODELS)


def test_scenarios_match_forecast():
    fc = pd.read_csv(S5 / "forecast.csv").set_index("fiscal_quarter")
    reg = pd.read_csv(S5 / "forecast_registered.csv").set_index("fiscal_quarter")
    sc = pd.read_csv(S5 / "scenarios.csv")
    assert set(sc.scenario) == {"Bear", "Base", "Bull", "Lead fades like peers"}
    for r in sc.itertuples():
        src = reg if r.scenario == "Lead fades like peers" else fc
        assert r.run_rate == pytest.approx(src.loc[r.fiscal_quarter, f"rr_p{r.percentile}"])


def test_final_and_registered_models_recorded():
    s = json.loads((S5 / "summary.json").read_text())
    assert set(s["selection"]["final"].values()) == {F.FINAL_BASE}
    assert pd.read_csv(S5 / "forecast.csv").model.eq(F.FINAL_BASE).all()
    reg = pd.read_csv(S5 / "forecast_registered.csv")
    assert reg.model.tolist() == [s["selection"]["registered"][str(h)] for h in reg.h]


def test_calibration_follows_registered_rule():
    """Stretch factors: on the grid, smallest reaching 80% comps coverage (research/step5_results.md section 6)."""
    import pandas as pd
    from src.models import forecast as F
    cal = pd.read_csv(F.S5 / "calibration.csv")
    cases = pd.read_csv(F.S5 / "backtest_cases.csv", parse_dates=["origin"])
    assert set(cal.model) == {"B1", "M1", "C2"} and set(cal.h) == {1, 2, 4}
    cal = cal[cal.model.isin(["B1", "M1"])]
    for r in cal.itertuples():
        assert 1.0 <= r.k <= 3.0 and round(r.k, 2) == r.k
        assert r.cov80_after_pct >= 80 or r.k == 3.0
        assert F.calibrate(cases, r.model, r.h)["k"] == r.k  # reproducible from the saved backtest


def test_calibrated_ranges_contain_unstretched_ranges():
    import pandas as pd
    from src.models import forecast as F
    a, b = pd.read_csv(F.S5 / "forecast_unstretched.csv"), pd.read_csv(F.S5 / "forecast.csv")
    assert (b.rr_p10 <= a.rr_p10 + 1).all() and (b.rr_p90 >= a.rr_p90 - 1).all()
    assert ((b.rr_p50 - a.rr_p50).abs() / a.rr_p50 < 0.02).all()

"""Step 3c: the feature tables are complete, aligned and free of look-ahead."""
from pathlib import Path

import numpy as np
import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed" / "step3"
KEYS = ["family", "entity", "variant", "quarter_end"]


def load(name):
    return pd.read_csv(P / name, parse_dates=["quarter_end"])


def test_no_duplicate_keys():
    for f in ["features_quarterly_dbx.csv", "features_quarterly_comps.csv"]:
        q = load(f)
        assert not q.duplicated(KEYS).any(), f


def test_dbx_quarters_are_fiscal_quarter_ends():
    q = load("features_quarterly_dbx.csv")
    assert set(q.quarter_end.dt.month.unique()) <= {1, 4, 7, 10}
    assert (q.quarter_end == q.quarter_end + pd.offsets.MonthEnd(0)).all()


def test_no_partial_or_future_quarters():
    q = load("features_quarterly_dbx.csv")
    assert q.quarter_end.max() <= pd.Timestamp("2026-10-31")  # Q4 FY27 is incomplete
    assert (q.months == 3).all()


def test_sql_connector_starts_with_its_first_full_quarter():
    q = load("features_quarterly_dbx.csv")
    s = q[(q.family == "pypi_client") & (q.entity == "DBX") & (q.variant == "share_total_all")]
    assert s.quarter_end.min() == pd.Timestamp("2021-10-31")  # first release Aug 2021


def test_yoy_matches_manual_calculation():
    q = load("features_quarterly_dbx.csv")
    s = q[(q.family == "pypi_client") & (q.entity == "DBX") & (q.variant == "share_sqlpeers_pip")].set_index("quarter_end")
    t, t4 = pd.Timestamp("2026-07-31"), pd.Timestamp("2025-07-31")
    assert np.isclose(s.loc[t, "yoy_log"], np.log(s.loc[t, "value"] / s.loc[t4, "value"]))


def test_ratios_are_positive_and_finite():
    q = load("features_quarterly_dbx.csv")
    assert (q.value > 0).all() and np.isfinite(q.value).all()
    assert np.isfinite(q.yoy_log.dropna()).all()


def test_comps_joined_to_revenue():
    c = load("features_quarterly_comps.csv")
    assert set(c.entity) == {"SNOW", "MDB", "DDOG", "ESTC", "CFLT"}
    assert c.rev_yoy_log.notna().sum() > 500
    # Confluent stopped filing after Dec 2025
    assert c[c.entity == "CFLT"].quarter_end.max() <= pd.Timestamp("2025-12-31")

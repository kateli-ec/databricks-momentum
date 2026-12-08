"""Fast checks on the Step 2 reconstruction inputs and the Snowflake degradation (no sampling)."""
import numpy as np
import pandas as pd

from src.models import inputs_databricks as inp
from src.models import validate_snowflake as vs


def test_inputs_trace_to_audit():
    df = inp.build()  # asserts every value against research/step2_disclosure_audit.csv
    assert len(df) == len(inp.ROWS)
    assert df.source_url.str.startswith("http").all()
    assert not df.kind.isin(["forecast"]).any()


def test_no_forecasts_or_third_party_in_inputs():
    audit = pd.read_csv(inp.AUDIT)
    used = audit.loc[[r[0] for r in inp.ROWS]]
    assert (used.bound != "forecast").all()
    assert (used.source_type != "third_party").all()


def test_granularity_and_headroom():
    assert inp.granularity(7000) == 500 and inp.granularity(4800) == 100 and inp.granularity(425) == 25
    assert inp.headroom_for(4800, 100) == 0.02
    assert abs(inp.headroom_for(7000, 500) - 0.6 * 500 / 7000) < 1e-12


def test_snowflake_floors_never_exceed_truth():
    truth = vs.snowflake_truth().set_index("end")
    obs = vs.degrade(vs.snowflake_truth())
    for r in obs[obs.kind == "floor"].itertuples():
        assert r.value <= truth.loc[r.date, "run_rate_usd_m"]
    for r in obs[obs.kind == "yoy_floor"].itertuples():
        assert r.value <= truth.loc[r.date, "yoy_pct"]


def test_fiscal_year_windows_are_twelve_months():
    df = inp.build()
    fy = df[df.kind.str.startswith("fy_")]
    months = ((fy.date.dt.year - fy.fy_start.dt.year) * 12 + fy.date.dt.month - fy.fy_start.dt.month + 1)
    assert (months == 12).all()


def test_page_dollar_columns_in_whole_dollars():
    """Page datasets store dollar figures in whole dollars, so a shown "$7.41B" agrees with its cell."""
    import json
    from pathlib import Path
    d = Path(__file__).resolve().parents[1] / "site" / "step2_data"
    q = json.loads((d / "rebuild_q.json").read_text())["rows"]
    last = [r for r in q if r["fiscal_quarter"] == "Q2 FY27"][0]
    assert 7.0e9 < last["rr_p50"] < 8.0e9 and isinstance(last["rr_p50"], int)
    assert 50 < last["yoy_pct_p50"] < 120  # percentages untouched
    v = {r["test"]: r for r in json.loads((d / "validation.json").read_text())["rows"]}
    assert v["fy25_holdout"]["unit"] == "usd" and v["fy25_holdout"]["value"] > 1e9
    assert v["snow_level"]["unit"] == "pct" and v["snow_level"]["value"] < 100

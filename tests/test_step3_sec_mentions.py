"""Step 3 extended protocol: SEC filing mentions are complete, traceable and exclude self-mentions."""
from pathlib import Path

import pandas as pd
import pytest

from src.collectors.common import RAW, load_raw
from src.collectors.sec_mentions import SELF_CIKS, TERMS

P = Path(__file__).resolve().parents[1] / "data" / "processed" / "step3"
pytestmark = pytest.mark.skipif(not (P / "sec_mentions_monthly.csv").exists(), reason="sec_mentions not built")


def test_raw_provenance():
    files = list((RAW / "sec_mentions").glob("*/*.json.gz"))
    assert files
    for f in files[:200]:
        r = load_raw(f)
        assert r["source_url"].startswith("https://efts.sec.gov/")
        assert r["retrieved_at"] and r["params"]["q"]


def test_monthly_complete_and_unique():
    m = pd.read_csv(P / "sec_mentions_monthly.csv", parse_dates=["month"])
    assert not m.duplicated(["month", "entity"]).any()
    assert set(m.entity) == set(TERMS)
    full = pd.date_range("2015-01-01", "2026-11-01", freq="MS")
    for _, g in m.groupby("entity"):
        assert len(full.difference(g.month)) == 0


def test_self_ciks_excluded():
    h = pd.read_csv(P / "sec_mentions_hits.csv", dtype={"cik": str})
    for ent, ciks in SELF_CIKS.items():
        assert not h[(h.entity == ent) & h.cik.isin(ciks)].shape[0]


def test_ttm_at_least_monthly():
    m = pd.read_csv(P / "sec_mentions_monthly.csv")
    assert (m.distinct_companies_ttm >= m.distinct_companies_month).all()

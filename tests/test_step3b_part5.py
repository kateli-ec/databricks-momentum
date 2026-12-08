"""Checks for the Step 3b Part 5 collectors: customer stories (Wayback) and Asset Bundles (GitHub)."""
import re
from pathlib import Path

import pandas as pd
import pytest

from src.collectors.common import fiscal_quarter_end, load_raw
from src.collectors.customer_stories import VENDORS

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed" / "step3b"
RAW = ROOT / "data" / "raw"


@pytest.mark.parametrize("source", ["wayback_customer_stories", "github_bundles"])
def test_raw_snapshots_have_provenance(source):
    files = sorted((RAW / source).glob("*/*.json.gz"))
    assert files, f"no raw snapshots for {source}"
    for f in files:
        raw = load_raw(f)
        assert raw["source_url"].startswith("http"), f
        assert raw["retrieved_at"][:4] == "2026", f


@pytest.mark.parametrize("ent,urlkey,slug", [
    ("DBX", "com,databricks)/customers/aon/genie", "aon/genie"),
    ("DBX", "com,databricks)/customers-4/data-team-effect/aggreko", "aggreko"),
    ("SNOW", "com,snowflake,resources)/case-study/kfc-enhances-data-sharing", "kfc-enhances-data-sharing"),
    ("SNOW", "com,snowflake)/en/why-snowflake/customers/all-customers/case-study/okta", "okta"),
    ("MDB", "com,mongodb)/solutions/customer-case-studies/coinbase", "coinbase"),
    ("DDOG", "com,datadoghq)/case-studies/booksy", "booksy"),
])
def test_slug_patterns(ent, urlkey, slug):
    assert re.match(VENDORS[ent][1], urlkey).group(1) == slug


def _check_long(df):
    assert list(df.columns[:5]) == ["entity", "quarter_end", "metric", "value", "notes"]
    qe = pd.to_datetime(df.quarter_end)
    assert (qe.map(fiscal_quarter_end) == qe).all()
    assert not df.duplicated(["entity", "quarter_end", "metric"]).any()
    assert df.value.ge(0).all()


def test_customer_stories_quarterly():
    df = pd.read_csv(P / "customer_stories_quarterly.csv")
    _check_long(df)
    assert set(df.entity) == {"DBX", "SNOW", "MDB", "DDOG", "ESTC", "CFLT"}
    new = df[df.metric == "new_customer_stories"]
    assert (new.groupby("entity").quarter_end.min() <= "2021-01-31").all()
    cum = df[df.metric == "cumulative_customer_stories"].groupby("entity").value.max()
    assert (cum == new.groupby("entity").value.sum()).all()


def test_github_bundles_quarterly():
    df = pd.read_csv(P / "github_bundles_quarterly.csv")
    _check_long(df)
    assert set(df.entity) == {"DBX"}
    assert {"bundle_owners_starting_all", "bundle_owners_active_all", "bundle_owners_stopped_all"} <= set(df.metric)

"""Checks on Step 3 collectors: HN, Stack Exchange, Wikipedia.

Raw snapshots carry provenance; processed tables have rows, expected coverage and no duplicates.
"""
import gzip
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
P3 = ROOT / "data" / "processed" / "step3"


def _csv(name: str) -> pd.DataFrame:
    p = P3 / name
    if not p.exists():
        pytest.skip(f"{name} not built yet")
    return pd.read_csv(p)


def _months(a: str, b: str) -> list[str]:
    return [m.strftime("%Y-%m") for m in pd.date_range(a, b, freq="MS")]


@pytest.mark.parametrize("source", ["wikipedia", "stackexchange", "hn"])
def test_raw_files_have_provenance(source):
    files = list((RAW / source).glob("*/*.json.gz"))
    if not files:
        pytest.skip(f"no raw files for {source}")
    for f in files:
        d = json.loads(gzip.decompress(f.read_bytes()))
        assert d.get("source_url", "").startswith("https://"), f
        assert d.get("retrieved_at"), f
        assert "data" in d, f


def test_wikipedia_monthly():
    d = _csv("wikipedia_monthly.csv")
    assert len(d) > 0
    assert not d.duplicated(["month", "series"]).any()
    want = _months("2015-07-01", "2026-11-01")
    for s, g in d.groupby("series"):
        assert sorted(g["month"]) == want, s
    assert (d["total_views"] > 0).all()
    assert d.loc[d.series == "Databricks", "value"].sum() > 0


def test_stackexchange_quarterly():
    d = _csv("stackexchange_quarterly.csv")
    assert len(d) > 0
    assert not d.duplicated(["series", "quarter_start"]).any()
    assert d["total_questions"].notna().all()
    # priority series are complete: Q1 FY15 (Feb 2014) to Q3 FY27 (Aug 2026 start)
    for s in ["databricks", "azure-databricks", "snowflake-cloud-data-platform", "google-bigquery"]:
        g = d[d.series == s]
        assert len(g) == 51, s
        assert g["quarter_start"].min() == "2014-02-01" and g["quarter_start"].max() == "2026-08-01"
    assert set(d["fiscal_quarter"].str[:1]) == {"Q"}


def test_hn_mentions_monthly():
    d = _csv("hn_mentions_monthly.csv")
    assert len(d) > 0
    assert not d.duplicated(["month", "series"]).any()
    want = _months("2010-01-01", "2026-11-01")
    for s, g in d.groupby("series"):
        assert sorted(g["month"]) == want, s
    assert (d["total_comments"] > 0).all() and (d["total_stories"] > 0).all()
    assert (d["value"] == d["stories"] + d["comments"]).all()
    # data-context Snowflake mentions are a subset of all "snowflake" matches
    sf = d[d.series == "snowflake"].set_index("month")["value"]
    raw = d[d.series == "snowflake_raw"].set_index("month")["value"]
    assert (sf <= raw).all()


def test_hn_hiring_monthly():
    d = _csv("hn_hiring_monthly.csv")
    assert len(d) > 0
    assert not d.duplicated(["month", "series"]).any()
    assert d["month"].min() <= "2011-05" and d["month"].max() == "2026-11"
    assert (d["total_posts"] > 0).all()
    assert (d["value"] <= d["total_posts"]).all()
    # the union pattern covers each component
    w = d.pivot_table(index="month", columns="series", values="value")
    assert (w["databricks_any"] >= w["databricks"]).all()

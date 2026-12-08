"""Step 3b: PyPI and YouTube collectors produce complete, traceable outputs."""
from pathlib import Path

import pandas as pd
import pytest

from src.collectors.common import RAW, fiscal_quarter, fiscal_quarter_end, load_raw

P = Path(__file__).resolve().parents[1] / "data" / "processed" / "step3"


def test_fiscal_quarter_labels():
    assert fiscal_quarter("2026-08-01") == "Q3 FY27"
    assert fiscal_quarter("2026-10-31") == "Q3 FY27"
    assert fiscal_quarter("2026-11-01") == "Q4 FY27"
    assert fiscal_quarter("2027-01-31") == "Q4 FY27"
    assert fiscal_quarter("2026-02-01") == "Q1 FY27"
    assert fiscal_quarter_end("2026-11-15") == pd.Timestamp("2027-01-31")
    assert fiscal_quarter_end("2026-05-02") == pd.Timestamp("2026-07-31")


@pytest.mark.parametrize("source", ["pypi", "youtube"])
def test_raw_files_have_provenance(source):
    files = list((RAW / source).glob("*/*.json.gz"))
    assert files, f"no raw files for {source}"
    for f in files:
        raw = load_raw(f)
        assert raw["source_url"].startswith("https://")
        assert raw["retrieved_at"]


def test_pypi_monthly():
    m = pd.read_csv(P / "pypi_monthly.csv", parse_dates=["month"])
    assert not m.duplicated(["month", "project", "installer_group"]).any()
    sql = m[m.project == "databricks-sql-connector"].groupby("month").downloads.sum()
    assert sql.index.min() <= pd.Timestamp("2021-09-01")
    # no gaps: every month from first to last is present
    full = pd.date_range(sql.index.min(), sql.index.max(), freq="MS")
    assert len(full.difference(sql.index)) == 0
    assert m.partial_month.sum() > 0 and m[m.partial_month].month.nunique() == 1


def test_pypi_total():
    t = pd.read_csv(P / "pypi_total_monthly.csv", parse_dates=["month"])
    assert not t.month.duplicated().any()
    assert t.month.min() == pd.Timestamp("2016-01-01")
    # The source has no rows for Apr 2016 (and thin Jan-Mar 2016); from 2017 it must be complete.
    full = pd.date_range("2017-01-01", t.month.max(), freq="MS")
    assert len(full.difference(t.month)) == 0
    assert (t.downloads > 0).all()


def test_youtube_quarterly():
    q = pd.read_csv(P / "youtube_quarterly.csv")
    d = q[q.term == "databricks"]
    assert len(d) == 47 and not d.duplicated("fiscal_quarter").any()
    assert (d.sample_n > 0).all()
    assert (d.sample_mentions <= d.sample_n).all()


def test_youtube_estimate_validation_recorded():
    v = pd.read_csv(P / "youtube_estimate_validation.csv")
    assert v.exhausted.all()
    # the reason upload counts are not used: the estimate overstates the pageable count
    assert (v.estimate_first_page > 5 * v.actual_unique_ids).all()

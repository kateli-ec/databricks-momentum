"""Checks for the npm, Trends, Greenhouse, USAspending and GitHub collectors (Step 3b)."""
from pathlib import Path

import pandas as pd
import pytest

from src.collectors.common import load_raw

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed" / "step3"
RAW = ROOT / "data" / "raw"


@pytest.mark.parametrize("source", ["npm", "trends", "greenhouse", "usaspending", "github"])
def test_raw_snapshots_have_provenance(source):
    files = sorted((RAW / source).glob("*/*.json.gz"))
    assert files, f"no raw snapshots for {source}"
    for f in files:
        raw = load_raw(f)
        assert raw["source_url"].startswith("http"), f
        assert raw["retrieved_at"][:4] == "2026", f
        assert "data" in raw


def test_npm_monthly():
    m = pd.read_csv(P / "npm_monthly.csv", parse_dates=["month"])
    assert len(m) > 500
    assert not m.duplicated(["package", "month"]).any()
    assert m.downloads.ge(0).all()
    dbx = m[m.package == "@databricks/sql"]
    assert dbx.month.min() <= pd.Timestamp("2022-12-01") and dbx.month.max() >= pd.Timestamp("2026-11-01")
    assert set(m.company) == {"Databricks", "Snowflake", "BigQuery", "MongoDB", "Datadog", "Elastic", "Confluent"}


def test_trends_monthly():
    t = pd.read_csv(P / "trends_monthly.csv", parse_dates=["month"])
    assert not t.duplicated(["company", "month"]).any()
    assert t.month.min() == pd.Timestamp("2004-01-01")
    assert t.month.max() >= pd.Timestamp("2026-11-01")
    assert t.interest.ge(0).all()
    assert t[t.company == "Databricks"].interest.max() <= 100


def test_greenhouse_snapshot():
    g = pd.read_csv(P / "greenhouse_jobs_snapshot.csv")
    assert not g.duplicated(["board", "job_id"]).any()
    dbx = g[g.board == "databricks"]
    assert len(dbx) > 100
    assert set(dbx.function) <= {"go_to_market", "r_and_d", "g_and_a", "other"}
    assert (dbx.function == "other").mean() < 0.05  # the classification rule covers Databricks' tree


def test_usaspending():
    a = pd.read_csv(P / "usaspending_awards.csv", parse_dates=["date"])
    assert len(a) > 0
    assert not a.duplicated(["level", "internal_id"]).any()
    assert a.date.min() >= pd.Timestamp("2014-10-01")
    assert a.date.max() <= pd.Timestamp("2026-12-05")
    q = pd.read_csv(P / "usaspending_quarterly.csv")
    assert q.n_awards.sum() == len(a)


def test_github_monthly():
    g = pd.read_csv(P / "github_monthly.csv", parse_dates=["month"])
    assert not g.duplicated(["repo", "month"]).any()
    assert set(g.repo) == {"apache/spark", "delta-io/delta", "mlflow/mlflow", "unitycatalog/unitycatalog"}
    assert g.month.max() < pd.Timestamp("2026-12-01")
    spark = g[g.repo == "apache/spark"]
    assert spark.month.min() <= pd.Timestamp("2016-01-01") and spark.commits.sum() > 1000

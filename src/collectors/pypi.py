"""PyPI downloads for Databricks packages, comps' client libraries and deflators.

Signals M1-M4 and dashboard items D2-D3 in research/step3_candidates.md.

Source: the public ClickHouse copy of the PyPI download logs (host sql-clickhouse.clickhouse.com,
user demo, database pypi). Each query and its result are saved as a raw snapshot.

Outputs (data/processed/step3/):
- pypi_monthly.csv: month x project x installer group, downloads
- pypi_total_monthly.csv: all of PyPI per month (the deflator), plus the installer mix of a
  reference basket (boto3, requests, numpy, pip)
- pypi_country_monthly.csv: Databricks packages by country (dashboard only)
- pypi_desktop_monthly.csv: client libraries and basket, Windows and macOS downloads only

Mirrors (bandersnatch, devpi, Nexus) are kept as their own installer group so they can be
excluded. The current month is partial and flagged. The source has no rows for Apr 2016 and
thin Jan-Mar 2016 (the PyPI log export started on 2016-01-22); analysis starts in 2021.

Usage: uv run python -m src.collectors.pypi
"""
import pandas as pd
import requests

from src.collectors.common import PROCESSED, RAW, fiscal_quarter, load_raw, save_raw, snapshot_dir

URL = "https://sql-clickhouse.clickhouse.com/"
START = "2016-01-01"

PACKAGES = {
    # Databricks: model candidates
    "databricks-sql-connector": "databricks", "dbt-databricks": "databricks",
    "databricks-sqlalchemy": "databricks", "databricks-connect": "databricks",
    # Databricks: context / product mix
    "databricks-sdk": "databricks_context", "databricks-cli": "databricks_context",
    "databricks-agents": "databricks_ai", "databricks-vectorsearch": "databricks_ai",
    "databricks-langchain": "databricks_ai", "databricks-ai-bridge": "databricks_ai",
    "databricks-openai": "databricks_ai", "databricks-mcp": "databricks_ai",
    "databricks-feature-engineering": "databricks_ml", "databricks-dlt": "databricks_pipelines",
    "databricks-labs-dqx": "databricks_pipelines",
    # Comps' client libraries
    "snowflake-connector-python": "comp_SNOW", "snowflake-snowpark-python": "comp_SNOW",
    "dbt-snowflake": "comp_SNOW", "google-cloud-bigquery": "comp_BQ", "dbt-bigquery": "comp_BQ",
    "pymongo": "comp_MDB", "ddtrace": "comp_DDOG", "elasticsearch": "comp_ESTC",
    "confluent-kafka": "comp_CFLT", "dbt-core": "dbt",
    # Open-source context
    "pyspark": "oss", "delta-spark": "oss", "deltalake": "oss", "mlflow": "oss", "mlflow-skinny": "oss",
    # Deflator basket
    "boto3": "deflator", "requests": "deflator", "numpy": "deflator", "pip": "deflator",
}
DBX_COUNTRY = [p for p, g in PACKAGES.items() if g == "databricks"]
DESKTOP = ["databricks-sql-connector", "snowflake-connector-python", "google-cloud-bigquery", "pymongo",
           "ddtrace", "elasticsearch", "confluent-kafka", "boto3", "requests", "numpy", "pip"]
# Extra packages for the per-company baskets (research/step3_candidates.md section 11)
BASKET_EXTRA = ["snowflake-sqlalchemy", "pandas-gbq", "sqlalchemy-bigquery", "motor", "mongoengine",
                "datadog", "datadog-api-client", "elasticsearch-dsl"]
MIRRORS = ("bandersnatch", "devpi", "Nexus", "Artifactory", "z3c.pypimirror")


def query(sql: str) -> list[dict]:
    r = requests.post(URL, params={"user": "demo", "default_format": "JSONEachRow"}, data=sql.encode(), timeout=600)
    r.raise_for_status()
    import json
    return [json.loads(line) for line in r.text.splitlines() if line]


def _plist(ps) -> str:
    return ",".join(f"'{p}'" for p in ps)


SQL = {
    "by_project_installer": f"""
        SELECT toStartOfMonth(date) AS month, project,
               multiIf(installer IN ('pip','uv','poetry','pdm'), installer,
                       installer IN {tuple(MIRRORS)}, 'mirror', installer = '', 'unknown', 'other') AS installer_group,
               sum(count) AS downloads
        FROM pypi.pypi_downloads_per_day_by_version_by_installer_by_type
        WHERE project IN ({_plist(PACKAGES)}) AND date >= '{{lo}}' AND date < '{{hi}}'
        GROUP BY month, project, installer_group ORDER BY month, project, installer_group""",
    "total": f"""
        SELECT toStartOfMonth(date) AS month, sum(count) AS downloads
        FROM pypi.pypi_downloads_per_day WHERE date >= '{{lo}}' AND date < '{{hi}}'
        GROUP BY month ORDER BY month""",
    # Desktop installs (Windows, macOS): continuous-integration servers run Linux, so these stand
    # for human developers. Client libraries and the reference basket only.
    "desktop": f"""
        SELECT toStartOfMonth(date) AS month, project, system, sum(count) AS downloads
        FROM pypi.pypi_downloads_per_day_by_version_by_system
        WHERE project IN ({_plist(DESKTOP)}) AND system IN ('Windows', 'Darwin')
          AND date >= '{{lo}}' AND date < '{{hi}}'
        GROUP BY month, project, system ORDER BY month, project, system""",
    "basket_extra": f"""
        SELECT toStartOfMonth(date) AS month, project,
               multiIf(installer IN ('pip','uv','poetry','pdm'), installer,
                       installer IN {tuple(MIRRORS)}, 'mirror', installer = '', 'unknown', 'other') AS installer_group,
               sum(count) AS downloads
        FROM pypi.pypi_downloads_per_day_by_version_by_installer_by_type
        WHERE project IN ({_plist(BASKET_EXTRA)}) AND date >= '{{lo}}' AND date < '{{hi}}'
        GROUP BY month, project, installer_group ORDER BY month, project, installer_group""",
    "country": f"""
        SELECT toStartOfMonth(date) AS month, project, country_code, sum(count) AS downloads
        FROM pypi.pypi_downloads_per_day_by_version_by_country
        WHERE project IN ({_plist(DBX_COUNTRY)}) AND date >= '{{lo}}' AND date < '{{hi}}'
        GROUP BY month, project, country_code ORDER BY month, project, country_code""",
}


FIRST_YEAR = {"country": 2021}


def fetch() -> None:
    """One raw file per query per calendar year (the public server caps results at 10,000 rows)."""
    out = snapshot_dir("pypi")
    last = pd.Timestamp.today().year
    for name, sql in SQL.items():
        for y in range(FIRST_YEAR.get(name, int(START[:4])), last + 1):
            f = out / f"{name}_{y}.json.gz"
            if f.exists():
                continue
            q = sql.replace("{lo}", f"{y}-01-01").replace("{hi}", f"{y + 1}-01-01")
            try:
                rows = query(q)
            except requests.HTTPError as e:
                msg = e.response.text[-300:] if e.response is not None else str(e)
                print(f"stopped at {name} {y}: {msg}")
                return
            save_raw(f, URL, rows, {"user": "demo", "database": "pypi", "sql": " ".join(q.split())})
            print(name, y, len(rows))


def _latest(name: str) -> dict:
    """Concatenate the yearly files of the most recent snapshot day."""
    day = sorted((RAW / "pypi").glob(f"*/{name}_[0-9][0-9][0-9][0-9].json.gz"))[-1].parent
    files = sorted(day.glob(f"{name}_[0-9][0-9][0-9][0-9].json.gz"))
    parts = [load_raw(f) for f in files]
    return {"retrieved_at": max(p["retrieved_at"] for p in parts), "data": [r for p in parts for r in p["data"]]}


def build() -> None:
    d = PROCESSED / "step3"
    d.mkdir(parents=True, exist_ok=True)
    raw = _latest("by_project_installer")
    if list((RAW / "pypi").glob("*/basket_extra_[0-9][0-9][0-9][0-9].json.gz")):
        raw = {"retrieved_at": raw["retrieved_at"], "data": raw["data"] + _latest("basket_extra")["data"]}
    retrieved = pd.Timestamp(raw["retrieved_at"])
    partial = retrieved.tz_localize(None).to_period("M").to_timestamp()

    def tidy(rows):
        df = pd.DataFrame(rows)
        df["month"] = pd.to_datetime(df["month"])
        df["downloads"] = df["downloads"].astype("int64")
        df["fiscal_quarter"] = df["month"].map(fiscal_quarter)
        df["partial_month"] = df["month"] >= partial
        return df

    m = tidy(raw["data"])
    m["group"] = m["project"].map(PACKAGES).fillna("basket_extra")
    m.to_csv(d / "pypi_monthly.csv", index=False)

    t = tidy(_latest("total")["data"])
    # Installer mix of the deflator basket: a check on whether the pip -> uv shift distorts the deflator.
    # (Total PyPI by installer would scan ~11.6B rows, above the public server's hourly read quota.)
    b = m[m["group"] == "deflator"].pivot_table(index="month", columns="installer_group", values="downloads", aggfunc="sum").fillna(0)
    t = t.set_index("month")
    t["basket_downloads"] = b.sum(axis=1).reindex(t.index)
    t["basket_pip_uv"] = (b.get("pip", 0) + b.get("uv", 0)).reindex(t.index)
    t["basket_uv_share"] = (b.get("uv", 0) / b.sum(axis=1)).reindex(t.index)
    t.reset_index().to_csv(d / "pypi_total_monthly.csv", index=False)

    if list((RAW / "pypi").glob("*/desktop_[0-9][0-9][0-9][0-9].json.gz")):
        dk = tidy(_latest("desktop")["data"])
        dk.to_csv(d / "pypi_desktop_monthly.csv", index=False)

    if list((RAW / "pypi").glob("*/country_[0-9][0-9][0-9][0-9].json.gz")):
        tidy(_latest("country")["data"]).to_csv(d / "pypi_country_monthly.csv", index=False)


if __name__ == "__main__":
    fetch()
    build()

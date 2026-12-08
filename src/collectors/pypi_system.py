"""PyPI downloads by operating system for customer tooling: Databricks and its two closest peers.

Step 4 close-out (research/step4_closeout.md): the Linux versus laptop split behind the driver map.
Linux downloads stand for servers and pipelines (expansion); Windows and macOS for people trying a
product (acquisition). The split is a proxy: some developers use Linux laptops, and CI also runs on
macOS and Windows.

Source: the public ClickHouse copy of the PyPI download logs (host sql-clickhouse.clickhouse.com,
user demo, database pypi), table pypi_downloads_per_day_by_version_by_system. All installers: the
table has no installer field. Each yearly query and its result are saved as a raw snapshot.

Output: data/processed/step4/pypi_system_monthly.csv (month x project x system group, downloads).

Usage: uv run python -m src.collectors.pypi_system
"""
import pandas as pd
import requests

from src.collectors.common import PROCESSED, RAW, fiscal_quarter, load_raw, save_raw, snapshot_dir
from src.collectors.pypi import URL, _plist, query

PROJECTS = {
    "databricks-sdk": "DBX", "databricks-sql-connector": "DBX", "dbt-databricks": "DBX",
    "snowflake-connector-python": "SNOW", "dbt-snowflake": "SNOW",
    "google-cloud-bigquery": "BQ", "dbt-bigquery": "BQ",
}
FIRST_YEAR = 2021
SQL = f"""
    SELECT toStartOfMonth(date) AS month, project,
           multiIf(system = 'Linux', 'Linux', system IN ('Windows', 'Darwin'), 'Desktop', 'Other') AS system_group,
           sum(count) AS downloads
    FROM pypi.pypi_downloads_per_day_by_version_by_system
    WHERE project IN ({_plist(PROJECTS)}) AND date >= '{{lo}}' AND date < '{{hi}}'
    GROUP BY month, project, system_group ORDER BY month, project, system_group"""


def fetch() -> None:
    out = snapshot_dir("pypi_system")
    for y in range(FIRST_YEAR, pd.Timestamp.today().year + 1):
        f = out / f"system_{y}.json.gz"
        if f.exists():
            continue
        q = SQL.replace("{lo}", f"{y}-01-01").replace("{hi}", f"{y + 1}-01-01")
        try:
            rows = query(q)
        except requests.HTTPError as e:
            raise SystemExit(f"stopped at {y}: {e.response.text[-300:] if e.response is not None else e}")
        save_raw(f, URL, rows, {"user": "demo", "database": "pypi", "sql": " ".join(q.split())})
        print("system", y, len(rows))


def build() -> None:
    day = sorted((RAW / "pypi_system").glob("*/system_[0-9][0-9][0-9][0-9].json.gz"))[-1].parent
    parts = [load_raw(f) for f in sorted(day.glob("system_*.json.gz"))]
    retrieved = pd.Timestamp(max(p["retrieved_at"] for p in parts)).tz_localize(None)
    df = pd.DataFrame([r for p in parts for r in p["data"]])
    df["month"] = pd.to_datetime(df["month"])
    df["downloads"] = df["downloads"].astype("int64")
    df["entity"] = df["project"].map(PROJECTS)
    df["fiscal_quarter"] = df["month"].map(fiscal_quarter)
    df["partial_month"] = df["month"] >= retrieved.to_period("M").to_timestamp()
    out = PROCESSED / "step4"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "pypi_system_monthly.csv", index=False)
    print(len(df), "rows")


if __name__ == "__main__":
    fetch()
    build()

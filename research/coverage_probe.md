# Data-source feasibility probe (2026-12-05)

Verdict per source: is it free and reachable, how much history, what granularity, what traps. Probe scripts were throwaway; real collectors come in Step 2.

| Source | Reachable / free | History | Granularity | Verdict | Traps found |
| --- | --- | --- | --- | --- | --- |
| PyPI downloads (public ClickHouse `sql-clickhouse.clickhouse.com`, user `demo`, db `pypi`) | Yes | 2016+ (per package since its first release) | Daily / monthly, by installer, country, version | **Core** | The documented ClickPy host `clickpy-clickhouse.clickhouse.com` refuses TLS; the same dataset lives on `sql-clickhouse`. **Total PyPI downloads grew ~1.8x in 2025 and ~1.8x again in 2026 YTD** (901B → 1.6T), so raw growth is mostly platform inflation: deflating is mandatory. |
| npm downloads API | Yes | 2015+ | Daily | Supporting | 18-month max per request; page through. `@neondatabase/serverless` (28.7M/yr) > `@databricks/sql` (6.5M/yr) |
| Greenhouse job board API, Databricks | Yes | **Current snapshot only** | Per posting, with department and location | Dashboard only; start weekly snapshots now | 847 open roles today. Wayback has no usable history: the careers page is JS-rendered (no counts in captures) and the API endpoint has only 6 captures. Snowflake is not on Greenhouse (404); MongoDB, Datadog and Elastic are. |
| SEC EDGAR XBRL company facts | Yes (User-Agent set via `.env`) | SNOW from FY Jan 2019, MDB 2017, DDOG 2017, ESTC 2017 | Quarterly | **Core for comps** | SNOW and MDB already have the quarter ended **Oct 31, 2026** (SNOW Q3 FY27 reported). Datadog is calendar-year (Sep 30). XBRL mixes quarterly and YTD values, so filter on ~90-day periods. Snowflake *product* revenue is not in XBRL; use total revenue or parse the release. |
| Google Trends (pytrends) | Yes, works today | 2004+ | Monthly for multi-year ranges | Supporting | **"snowflake" as a term is polluted by weather** (Dec 2026 = 87 vs 37 in Oct). Use Google's entity/topic IDs (e.g., Snowflake Inc.) rather than raw words. pytrends is unofficial and rate-limited: save snapshots. |
| GitHub REST API | Yes | Full repo history | Per event | Context only | Unauthenticated limit is 60/hour; a `GITHUB_TOKEN` in `.env` raises it to 5,000. Stars today: Spark 44.7k, MLflow 29.1k, Delta 9.1k, Unity Catalog 3.6k |
| Terraform Registry, `databricks/databricks` | Yes | **Cumulative total only** (276.9M downloads) | Snapshot | Optional; weekly snapshots | No history; would need weeks of snapshots to be useful |

## PyPI candidates: volume and history

Last 12 months of downloads (Nov 2025–Nov 2026), millions:

| Package | First month | Last-12m (M) | What it proxies | Clean? |
| --- | --- | --- | --- | --- |
| databricks-sdk | 2023-03 | 1,273 | General platform automation | **No.** `mlflow-skinny` depends on it (`databricks-sdk>=0.20`), so every MLflow install pulls it. Must net out or drop |
| databricks-sql-connector | 2021-08 | 974 | SQL warehouse queries from external tools (BI, ETL, apps) | **Mostly.** No Databricks parents except dbt-databricks and databricks-sqlalchemy, which are themselves Databricks-only |
| databricks-sqlalchemy | 2024-01 | 304 | SQL from Python apps / BI | Yes, but short history |
| databricks-cli | 2017-06 | 171 | Legacy CLI (being replaced by Go CLI, not on PyPI) | Declining by design: avoid |
| databricks-connect | 2018-12 | 127 | Developers running code against clusters from IDEs | Yes; version rewrite in 2023 is a break |
| dbt-databricks | 2021-12 | 88 | Analytics engineering on Databricks SQL | Yes (Databricks-only), but rides dbt adoption → compare with dbt-snowflake |
| databricks-agents / -langchain / -vectorsearch / -ai-bridge / -openai / -mcp | 2024–2025 | 9–73 | AI / agent products | Yes; short history, use for product mix only |
| databricks-feature-engineering, databricks-dlt, databricks-labs-dqx | 2023–2025 | 22–70 | ML features, pipelines, data quality | Yes; short |
| mlflow, mlflow-skinny, pyspark, delta-spark, deltalake | 2017–2021 | 248–644 | Open-source ecosystem | **No**: used widely off Databricks. Context only |
| snowflake-connector-python | 2016-01 | 1,975 | Snowflake equivalent of the SQL connector | Comp; pulled by snowpark and dbt-snowflake (all Snowflake-only) |
| google-cloud-bigquery | 2016-09 | 1,969 | BigQuery equivalent | Comp; also pulled by many GCP tools |
| dbt-snowflake / dbt-bigquery | 2019-02 | 110 / 58 | dbt on competitors | Comp for dbt-databricks |
| pymongo / ddtrace / elasticsearch | 2016–2017 | 1,141 / 474 / 619 | Comps' client libraries | Comps panel |

Deflators available: total PyPI downloads per month, or a basket such as `boto3` / `pip`.

## Implications for Step 2
1. Best Databricks adoption signal is **databricks-sql-connector** (+ sqlalchemy, dbt-databricks), deflated, with history to Aug 2021: about 20 fiscal quarters.
2. `databricks-sdk` is usable only as **sdk minus mlflow-skinny-driven installs** (approximate), or not at all.
3. Comps panel is feasible: client-library downloads + EDGAR revenue for SNOW, MDB, DDOG, ESTC, 2017+.
4. Job postings: Databricks-only, current snapshot by department/region; history cannot be rebuilt for free.
5. Trends: use topic IDs, not words.

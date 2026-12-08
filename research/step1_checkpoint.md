# Step 1 checkpoint: what we know, and decisions to lock

Date: 2026-12-05. Supporting files: `research/context.md`, `research/growth_at_scale.md`, `research/coverage_probe.md`, `research/arr_disclosures_notes.md`, `data/ground_truth/*.csv`.

## 1. What we know (one screen)

- **Scale and trajectory.** Company run-rate: >$4.0B (Jul 2025) → >$4.8B (Oct 2025) → >$5.4B (Jan 2026) → $6.9B (mid-Jun 2026, told to analysts) → >$7.0B (Jul 2026). Stated YoY rose >50% → >55% → >65% → >80%. **No disclosure yet for the quarter ended Oct 31, 2026.** Funding talks at ~$225–232B are in the news. No S-1; the CEO has said no IPO in 2026.
- **Mix.** Data warehousing ("Lakehouse") >$1.5B, growing >100%. AI products $1.7B (Jun 2026, CNBC). Lakebase (Neon) >$100M. Customers >$1M: 1,000+. Customers >$10M: 100+. Net retention >140% through Feb 2026, not disclosed since.
- **Category is re-accelerating.** Snowflake product revenue growth went 30% → 34% → 37% → 45% over the last four quarters (Q3 FY27 reported Dec 2). Hyperscalers are accelerating too (AWS +39%, Azure +48% in Q3 2026). Databricks still grows ~2x Snowflake at the same ~$7B scale, but **part of its acceleration is the tide**.
- **Debates.** Gross margin pressure from AI-agent query volume ("will go lower"). Azure dependence alongside Microsoft Fabric. Durability of AI revenue. Retirement of the Standard tier (Oct 2025 on AWS/GCP, Oct 2026 on Azure) works as a price increase, which could flatter 2026 growth.
- **Data reality.** Total PyPI downloads grow ~1.8x per year, so raw download growth is meaningless until deflated. `databricks-sdk` is contaminated by MLflow. Job history cannot be rebuilt for free. "snowflake" in Google Trends is polluted by weather.

## 2. Decision A: modeling target

Proposal:
1. **Primary target:** company total run-rate at fiscal quarter-ends, `use_in_model = true` rows in `data/processed/arr_quarterly.csv`, 2022 onward.
2. **Secondary points:** prior-year values implied by stated YoY (e.g., Jul 2024 ≈ $2.67B, Oct 2024 ≈ $3.10B, Jan 2025 ≈ $3.27B), down-weighted and flagged. Cross-checks agree: the implied Jul 2022 value is $1.0B vs the reported $1B; the implied end-2020 value is $444M vs the reported $425M.
3. **Provided annual series:** long-history context and a cross-check; not mixed into the quarterly fit.
4. **Momentum measure:** sequential net-new run-rate; YoY reported as derived.
5. **Excluded:** forecasts ($2.4B, $3B, $3.7B), third-party estimates (benchmarks only), recognised FY revenue (different concept).

## 3. Decision B: signal list (locked before looking at correlations)

| # | Signal | Proxies | Source | Role |
| --- | --- | --- | --- | --- |
| 1 | SQL / integration adoption: `databricks-sql-connector` + `databricks-sqlalchemy` + `dbt-databricks`, deflated by total PyPI | Paid SQL workloads from external tools (the >$1.5B, >100% segment) | PyPI | **Core, model** |
| 2 | Share vs competitors: signal 1 ÷ `snowflake-connector-python` and ÷ `google-cloud-bigquery`; `dbt-databricks` ÷ `dbt-snowflake` | Share gain vs category | PyPI | **Core, model** |
| 3 | Developer platform usage: `databricks-connect` + (`databricks-sdk` net of `mlflow-skinny`) | Engineers running code against Databricks | PyPI | Core, model (sdk part tested with and without the netting) |
| 4 | AI product basket: `databricks-agents`, `-langchain`, `-openai`, `-vectorsearch`, `-mcp`, `-ai-bridge` | AI segment ($1.7B) | PyPI | Product mix, dashboard (too short for the model) |
| 5 | Lakebase basket: npm `@databricks/lakebase`, `@neondatabase/serverless`, `neonctl` | Lakebase segment | npm | Product mix, dashboard |
| 6 | Open roles by department and region | Go-to-market investment | Greenhouse (weekly snapshots from now) | Dashboard only |
| 7 | Search interest, Databricks vs Snowflake (topic IDs) | Top-of-funnel demand | Google Trends | Supporting, model candidate |
| 8 | Category control: Snowflake, Datadog, MongoDB revenue growth; hyperscaler growth | The tide | SEC EDGAR | **Model covariate / comps target** |

Context only: GitHub activity (MLflow, Delta, Unity Catalog), Terraform provider snapshots, events timeline.

**Rejected, with reasons for the memo:** raw `databricks-sdk` (MLflow dependency), `pyspark` / `mlflow` / `deltalake` (used widely off Databricks), `databricks-cli` (legacy, declining by design), GitHub stars as a headline (attention, not consumption), Stack Overflow (site-wide decline), GH Archive 2025+ (undercounts non-push events), LinkedIn and paid panels (terms of service / not free), raw "snowflake" search term (weather).

## 4. Decision C: comps panel

Snowflake, Datadog, MongoDB, Elastic. EDGAR quarterly revenue 2017+ (~25–28 quarters each). Matched client libraries: `snowflake-connector-python`, `ddtrace`, `pymongo`, `elasticsearch`. Matched Trends topics. Used to test whether deflated client-library download growth leads revenue growth, out of sample by company.

## 5. Proposed Step 2 (next session)

1. Collectors with raw snapshots + tests: PyPI (ClickHouse), npm, EDGAR, Trends, Greenhouse (first snapshot), GitHub.
2. Feature pipeline: deflate, align to fiscal quarters (each comp on its own calendar), growth rates, coverage table.
3. Start weekly snapshot workflow (Greenhouse, Terraform) so the "ongoing" story begins now.

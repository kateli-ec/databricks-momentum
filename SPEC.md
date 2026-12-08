# SPEC: Databricks Alternative Data Package and ARR Forecast

## Question
Is Databricks' ARR growth accelerating, stable or decelerating, and why?

## Deliverables
1. **Dashboard** (static site, reachable by outside reviewers, optionally password-protected)
   - Momentum: the call in one sentence; composite signal vs run-rate growth; signal scorecard
   - Adoption: customer-linked package downloads, deflated, YoY
   - Product mix: AI / SQL / Lakebase proxies vs company segment disclosures
   - Competition: Databricks vs Snowflake / BigQuery on identical metrics; growth at equal scale vs public comps
   - Go-to-market: open roles by function and region
   - Forecast: fan chart, baselines, scenario table, backtest errors
   - Data and methods: sources, last refresh, coverage table, limitations
2. **Forecasting model** using selected alt-data signals + historical ARR, with:
   - modelling approach and key assumptions
   - which signals were most predictive and how that was determined
   - ARR growth outlook (bear / base / bull) for upcoming fiscal quarter-ends
3. **Code repository** that rebuilds data, model and site from raw snapshots.
4. **Memo** (~2 pages): call + outlook first, exhibits, signals chosen/rejected, method and validation, limitations, what paid data would add.

## Evaluation focus
Meaningful alternative data · insightful analysis · sound methodology (feature selection, validation, handling limited data) · clear communication for investors.

## Definition of done
- Every number traces to a raw snapshot with source URL and retrieval time, or to a sourced ground-truth row.
- `uv run pytest` passes (row counts, date coverage, no duplicate dates, sources present, no look-ahead).
- Models are reported out of sample against naive baselines.
- Dashboard shows last-refresh date; a scheduled workflow can refresh data.
- README explains rebuild steps and has a data dictionary.

## Timeline
Due Tue Dec 8, 2026. Step 1 (Dec 5): context, repo, ground truth, feasibility. Step 2: signals and collection. Step 3: model. Step 4: dashboard and memo.

# Project
Alternative-data package and ARR growth forecast for Databricks, for an investment audience.
Deliverables and definition of done are in SPEC.md. Decisions and their reasons are in DECISIONS.md.

# Commands
- Install: `uv sync`
- Run a script: `uv run python -m src.<module>`
- Tests: `uv run pytest` (run before calling a task done, and show the output)

# Data rules
- Free, public sources only. No paid APIs and no logged-in scraping.
- Never generate, mock, estimate or hard-code data. If a source fails, stop and report the error.
- Every raw file records its source URL and retrieval time. Never edit data/raw/.
- data/ground_truth/arr_disclosures.csv is hand-checked by Kate. Propose changes, do not make them silently.
- PyPI history comes from the public ClickHouse (host sql-clickhouse.clickhouse.com, user demo, database pypi), not BigQuery.
- GitHub data comes from the GitHub API, not GH Archive (undercounts non-push events since mid-2025).
- Secrets live in .env (SEC_USER_AGENT, GITHUB_TOKEN). Never print, log or commit them.

# Analysis rules
- Databricks fiscal quarters end Jan 31, Apr 30, Jul 31 and Oct 31. Align every series to them.
- Model growth rates, never levels. Never fit on naively interpolated target points; the forecasting target is the reconstructed run-rate path (data/processed/step2/), used with its uncertainty.
- Primary momentum measure: sequential net-new ARR; YoY is derived.
- Report every model out of sample against simple baselines.
- No look-ahead: a signal dated after a quarter-end cannot predict that quarter.
- Log each modelling choice and its reason in DECISIONS.md.

# Privacy
- Keep the case brief, the requesting firm's name and personal emails out of every committed file and commit message.

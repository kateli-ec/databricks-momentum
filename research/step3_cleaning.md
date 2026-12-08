# Step 3c: cleaning and transforming the signals

Written 2026-12-06. Code: `src/features/build_features.py`. Outputs: `data/processed/step3/features_*.csv`. Tests: `tests/test_step3_features.py`.

**Conclusion.** Raw activity counts cannot be used for 2026. Platform-wide shocks dominate them:
- PyPI's installer shift to uv;
- an automated PyPI download source that switched off in late Aug 2026;
- npm downloads up 2–3× across the registry;
- Stack Overflow's collapse;
- a break in Google Trends after Aug 2026.

A company's **share of its peer group** survives these shocks, because they hit every peer alike. Every feature is therefore built as a ratio, in several variants. The comps test in step 3d chooses the variant. Because shares measure relative growth, the step 3d model will treat Databricks' growth as peer-group revenue growth (known exactly from EDGAR) plus a relative term from the shares.

**Approach.**
- Each signal is a numerator (the company's own activity) over a denominator that removes platform effects.
- Months are aggregated to quarters as a ratio of sums. A quarter is kept only if all three months are complete.
- Growth is measured in log points: YoY = ln(value / value four quarters earlier). The earlier quarter is matched by date, never by row position.
- Databricks quarters end Jan, Apr, Jul and Oct. Each comp is aligned to its own reporting quarters and joined to its own revenue growth and to the average revenue growth of the other comps.
- No feature is compared with Databricks' rebuilt revenue in this step. The choice of variant is reserved for the comps test, so the Databricks data cannot influence it.

## 1. Findings by source

### PyPI (M1–M4)

- **Approach.** Mirror downloads are excluded. Six variants are built for client libraries:
  - share of all PyPI;
  - pip-only share of a reference basket (boto3, requests, numpy, pip);
  - share of the seven client libraries, all installers and pip only;
  - share of the SQL-warehouse peers (Databricks, Snowflake, BigQuery), all installers and pip only.

  dbt adapters get the same treatment against the three adapters. `databricks-sqlalchemy` and `databricks-connect` get the first two variants only.
- **Result.**
  - `databricks-sql-connector`'s spike from Apr to Jul 2026 and its fall afterwards follow its uv share, which went from 40% to 77% (May) and back to 20% (Sep).
  - Total PyPI downloads fell from about 4.0B a day to 2.7B in late August 2026. No days are missing in the source, so a large automated source stopped.
  - The reference basket was inflated too: boto3 roughly doubled between Apr and Jul 2026.
  - On the absolute variants, Snowflake's connector fell 51% YoY as a share of all PyPI in the quarter to Oct 2026 (−46% as a pip share of the reference basket), while Snowflake's reported revenue grew 43%.
  - On pip-only SQL-peer share, Databricks is steady at 14–16% from Q1 FY26 to Q3 FY27.
  - Databricks' share of pip downloads of the three dbt adapters rose from 15% (Q2 FY25) to about 40% (FY27).
- **Conclusion.** The absolute variants (share of all PyPI, share of the basket) are unreliable from 2025. The peer-share variants are the likely winners, but step 3d decides. `databricks-sqlalchemy` has 7 YoY quarters and fails the 12-quarter history rule.

### npm (M5)

- **Approach.** Share of seven peer packages (sum and median). npm has no free registry-wide total.
- **Result.** Every package rose 2–3× in 2026. `@databricks/sql`'s share of peers rose from 0.4% (Q2 FY25) to 1.5% (Q3 FY27).
- **Conclusion.** 13 YoY quarters: just passes the history rule.

### Wikipedia (M8)

- **Approach.** Views of each company article per billion total English Wikipedia views, plus share of the seven company articles (sum and median).
- **Result.**
  - Datadog's views tripled from Jan 2025 to Jan 2026 and then fell back, probably automated traffic counted as human visits. Because the peer total is a sum, this alone moves every company's share; Databricks' apparent jump in Q1 FY27 is Datadog's spike ending.
  - The median-peer variant avoids this, but is noisy because the median article is small (2–5k views a month).
  - Total English Wikipedia views fell from 7.4B to 5.6B a month over 2025–26.
- **Conclusion.** Usable but noisy. A single peer's anomaly can move a sum-based share.

### Google Trends (M10)

- **Approach.** Share of the seven company topics (sum and median), from 2019 only.
- **Result.**
  - Snowflake's topic is near zero before 2018, so earlier months are dropped.
  - After Aug 2026 every topic falls, BigQuery's by about 80%. Shares partly absorb this: Databricks is at 30–32% of the peer group through Q3 FY27.
- **Conclusion.** 27 YoY quarters. Q3 FY27 is flagged as possibly affected by the break.

### Stack Overflow (M9)

- **Approach.** Questions per total questions, and share of the Databricks, Snowflake and BigQuery tags.
- **Result.** Total questions fell from about 140,000 a quarter in early 2024 to 2,774 in Q3 FY27. The Snowflake tag had 3 questions that quarter. Only three companies were collected, because of the API's daily limit.
- **Conclusion.** It cannot measure current quarters. **Expected to fail** the comps test: there is only one public comp (Snowflake) and too few recent questions. It is kept in the tables for the 2016–2023 history.

### YouTube (D5), GitHub (C1), job postings (D1), federal contracts (D4)

Dashboard or context only, as set in step 3a. They need no transforms for the model. YouTube upload counts failed validation (`step3_candidates.md`, section 6).

### Hacker News (M6, M7)

- **Approach.**
  - **Mentions:** stories plus comments per month for each company, divided by all HN items, plus share of the 7 companies (sum and median).
  - **Job posts:** top-level posts in the monthly "Who is hiring" threads that name each company's products, divided by all posts, plus share of peers. Databricks counts as registered in step 3a: Databricks, Spark, Delta Lake or Unity Catalog.
  - Zero months after a series' first activity are kept as real counts.
- **Result.**
  - Snowflake mentions need a data-platform context word; about 45% of raw matches pass.
  - Databricks has only about 20 job posts a year, so quarterly values are noisy.
  - Databricks' share of Databricks + Snowflake mentions rose from 28% (2020) to 51–53% (2025–26).
- **Conclusion.** 43 YoY quarters for both signals, so both pass the history rule. Results are in `step3_screening.md`.

### Extended families (step3_candidates.md sections 10 and 11)

- **PyPI desktop installs (`pypi_desktop`).**
  - *Approach:* downloads from Windows and macOS only, all installers, for the seven client libraries and the reference basket. Variants: share of peers, ratio to median peer, share of basket.
  - *Result:* desktop downloads are a small, steadier slice. They avoid most CI automation but still include the uv shift.
  - *Conclusion:* 16 Databricks YoY quarters; passes the history rule.
- **SEC filing mentions (`sec_mentions`).**
  - *Approach:* EDGAR full-text search. Distinct companies whose filings mention each term over a trailing 12 months, sampled monthly, excluding the company's own filings.
  - *Result:* companies mentioning Databricks rose from 9 (Oct 2021) to 78 (Oct 2026), almost level with Snowflake (71 → 80). Elastic, BigQuery and Confluent average fewer than 10 and are dropped, as pre-registered. "Snowflake" picks up some unrelated uses (e.g. Snowflake, Arizona), kept because the term was fixed in advance.
  - *Conclusion:* three comps (Snowflake, MongoDB, Datadog), which meets the 3-comp minimum exactly.
- **PyPI package baskets (`pypi_basket`).**
  - *Approach:* each company's downloads summed over its own client packages (4 for Databricks; see section 11). Variants: share of the seven baskets (pip and all installers), ratio to the median basket.
  - *Result:* dependencies are double-counted (an install of `dbt-databricks` also downloads `databricks-sql-connector`). This applies to all companies and is accepted.
- **New GitHub repositories (`github_repos`).**
  - *Approach:* GitHub search API, repositories created each month from Jan 2015 to Nov 2026 whose name or description contains the term, excluding each company's own organisations. 1,001 monthly counts, none flagged incomplete.
  - *Result:* creation counts rose sharply for every platform in 2025–26 (Databricks 5,926 → 37,971 a year, BigQuery 2,369 → 12,032), most likely from AI-generated and AI-assisted repositories. Databricks' share of the seven rose from 5% (Q2 FY24) to 22% (Q3 FY27).
  - *Conclusion:* use shares only; the raw counts carry the 2025–26 platform shock.

## 2. Quality flags carried into step 3d

| Flag | Affects | Treatment |
|---|---|---|
| PyPI uv shift (2025–26) | All-installer PyPI variants | pip-only and peer-share variants built |
| PyPI automated source off (Aug 2026) | Share of all PyPI | Peer shares cancel most of it, but Databricks lost more than its peers (DECISIONS.md, 2026-12-06), so its Q3 FY27 shares are biased down |
| PyPI source gap (Apr 2016) | None (analysis starts 2021) | Noted |
| npm registry inflation (2026) | Raw npm counts | Share of peers only |
| Datadog Wikipedia spike (Jan 2025–Jan 2026) | Wikipedia sum-of-peers share | Median-peer variant built |
| Google Trends break (after Aug 2026) | Q3 FY27 Trends values | Flagged. If Trends is selected, Q3 FY27 is reported with and without it |
| Stack Overflow collapse (2024–26) | All Stack Overflow variants | Expected to fail the comps test |
| GitHub repository boom (2025–26) | Raw GitHub repository counts | Share of peers only |
| SEC term noise ("Snowflake") | SEC mentions | Kept as pre-registered; noted |
| Comp calendars | Datadog and Confluent report calendar quarters | Each comp uses its own quarters, and peer revenue growth is matched within 45 days |

## 3. What the feature tables hold

| File | Rows | Contents |
|---|---|---|
| `features_monthly.csv` | 11,001 | family, entity, variant, month, numerator, denominator, value |
| `features_quarterly_dbx.csv` | 3,871 | All entities on Databricks' fiscal quarters, with YoY and QoQ log growth |
| `features_quarterly_comps.csv` | 1,888 | Each comp on its own quarters, with its revenue YoY, peer-average revenue YoY, and relative revenue YoY (own minus peer average) |

Databricks YoY quarters available by family:

| Family | YoY quarters | Passes 12-quarter rule |
|---|---|---|
| PyPI SQL connector | 17 | Yes |
| PyPI dbt adapter | 15 | Yes |
| PyPI databricks-connect | 27 | Yes (2023 rewrite flagged) |
| PyPI databricks-sqlalchemy | 7 | **No** |
| npm | 13 | Yes |
| Wikipedia | 41 | Yes |
| Google Trends | 27 | Yes |
| Stack Overflow | 39 (few recent questions) | Yes on count, but see above |

# Step 3a: candidate signals and selection rules

Written 2026-12-05, before any of these signals is collected or compared with revenue. The rules in section 5 are fixed now so that the choice of features cannot be tuned to the result.

**Conclusion.** 33 ideas were considered. Ten are model candidates, eight are dashboard only and two are context. Twelve are left out: ten because no free source has history (or the free version would breach terms of service), and two free sources because feasibility checks showed they are too noisy (section 8). YouTube upload counts were moved from model candidate to dashboard after a validation test (section 6). The main defence against overfitting about 20 quarters of rebuilt revenue is a two-stage test: signals are first tested on public comps whose revenue is known exactly, and only the transform and lead chosen there are tested on Databricks.

**Approach.** For every candidate we state what part of the business it stands for, which direction it should move, how far it should lead revenue, where the free data comes from and how much history it has. Each candidate is then assigned a role: model candidate, dashboard only, or context. The selection rules and the two-stage test (section 5) decide which model candidates survive.

## 1. Constraints

- **Free and public data only.** No paid datasets, trials or subscriptions. This rules out the vendors that usually supply alternative data for private software companies (card panels, technographics, cloud-spend panels, secondary-market prices). Section 4 lists what this costs us. The dashboard states the same caveat.
- **No generated, mocked, estimated or hard-coded data.** Every number traces to a raw snapshot saved with its source URL and retrieval time.
- **No look-ahead.** A feature for a fiscal quarter uses only data published by that quarter's end.
- **Terms of service respected.** Nothing is scraped from sites whose terms forbid it (LinkedIn, Glassdoor, Blind).

## 2. Target

- **Databricks:** the Step 2 rebuilt run-rate (`data/processed/step2/`), with all 4,000 posterior draws. The measure is YoY log growth of the fiscal-quarter-end run-rate, with net-new ARR as the check. Fiscal quarters end Apr 30, Jul 31, Oct 31 and Jan 31.
- **Comps:** quarterly revenue reported to the SEC (EDGAR XBRL) for Snowflake, MongoDB, Datadog and Elastic. Confluent is added to the stage-1 panel with history through Dec 2025: IBM's acquisition closed in March 2026 and it no longer files (section 8). Its client library is `confluent-kafka`.

## 3. Candidate inventory

Expected sign is the direction of the link between the signal's growth and revenue growth. Lead is in fiscal quarters (0 = same quarter).

### 3.1 Model candidates

| # | Signal | Free source | What it stands for | Sign | Lead | History | Comp analogue | Known traps |
|---|---|---|---|---|---|---|---|---|
| M1 | `databricks-sql-connector` downloads, share of all PyPI | PyPI dataset on public ClickHouse | SQL warehouse usage from external tools (BI, ETL, apps): consumption | + | 0–1 | 2021-08 | `snowflake-connector-python`, `pymongo`, `ddtrace`, `elasticsearch` | Total PyPI grew ~1.8× a year, so it must be deflated; CI pipelines reinstall on every run; mirrors |
| M2 | `dbt-databricks` downloads, share of PyPI and of all dbt adapters | PyPI | Analytics engineering on Databricks SQL | + | 0–1 | 2021-12 | `dbt-snowflake`, `dbt-bigquery` | Rides overall dbt adoption, so also measure share of dbt adapters |
| M3 | `databricks-sqlalchemy` downloads | PyPI | SQL from Python apps | + | 0–1 | 2024-01 | — | Short history; likely fails the 12-quarter rule, kept for the dashboard if so |
| M4 | `databricks-connect` downloads | PyPI | Developers running code on clusters from an IDE | + | 0–1 | 2018-12 | — | Rewritten in 2023 (v13): structural break |
| M5 | `@databricks/sql` downloads | npm API | SQL from JavaScript apps | + | 0–1 | 2022 | `snowflake-sdk` | Small volumes; CI noise |
| M6 | Job posts at other companies naming Databricks / Spark / Delta / Unity Catalog, share of all posts | HN "Who is hiring" monthly threads via the Algolia HN API | Demand for Databricks skills outside the company: adoption that leads spend | + | 1–2 | ~2011 | Snowflake, BigQuery, MongoDB, Datadog, Elastic mentions | Posters skew toward startups and the US; a few hundred posts a month |
| M7 | HN stories and comments mentioning Databricks, share of voice vs peers | Algolia HN API | Developer attention | + | 0–2 | 2007 | Same for each comp | Spikes on funding, acquisitions and outages: needs event flags |
| M8 | Wikipedia pageviews, Databricks article, share of voice vs peers | Wikimedia pageviews API | General mindshare | + | 0–2 | 2015-07 | Each comp's article | Bots partly filtered (use `user` agent type); article renames |
| M9 | Stack Overflow questions tagged `databricks` / `azure-databricks` / `delta-lake`, share of voice | Stack Exchange API | Active developer use | + | 0–1 | 2016 | Each comp's tags | Overall SO volume has fallen sharply since 2023 (AI assistants): use share of voice, not counts |
| M10 | Google Trends, Databricks topic vs Snowflake topic | Google Trends (pytrends) | Search interest | + | 0–2 | 2004 | Each comp's topic | Use topic IDs: the word "snowflake" is polluted by weather; unofficial and rate-limited, so snapshots are saved |

### 3.2 Dashboard only

These are shown on the dashboard but not used in the model, because they lack history, are too lumpy, or measure expectations rather than revenue.

| # | Signal | Free source | Why not in the model |
|---|---|---|---|
| D1 | Databricks open roles by department and region; sales-to-engineering ratio | Greenhouse job board API | Current snapshot only; no free history. Weekly snapshots start now |
| D2 | Download share by country | PyPI dataset (country field) | Mix, not momentum; shows international expansion |
| D3 | AI packages (`databricks-agents`, `-vectorsearch`, `-langchain`, `-mcp`) and `databricks-dlt` | PyPI | 2024–25 history only; compared with the disclosed AI run-rate in the product-mix section |
| D4 | Federal contracts and subcontracts naming Databricks; EU tender notices | USAspending.gov API; EU TED API | Thin slice of revenue, lumpy awards, often hidden behind resellers |
| D5 | YouTube: video categories, own-channel vs third-party share, comment sentiment and frequent adjectives | YouTube Data API | Upload counts failed validation (section 6); tone has no tested link to revenue |
| D6 | HN comment sentiment and frequent adjectives | Algolia HN API | Same |
| D7 | Valuation from disclosed rounds and tenders vs Snowflake's EV / revenue | Company releases, Form D, EDGAR | Measures investor expectations, not revenue |
| D8 | Databricks Marketplace listing count | Marketplace page | Snapshot only |

### 3.3 Context

| # | Signal | Free source | Role |
|---|---|---|---|
| C1 | GitHub stars, forks and contributors: Spark, Delta, MLflow, Unity Catalog | GitHub REST API | Open-source health. Used widely off Databricks, so not a revenue signal. The stargazer list stops at 40,000, which truncates Spark's history |
| C2 | Open-source packages: `pyspark`, `delta-spark`, `deltalake`, `mlflow` | PyPI | Same reason |

## 4. Left out, with reasons

"Paid only" ✓ means no free source with history exists; ✗ means a free source exists but fails for the reason given.

| Idea | What it could tell us | Paid only | Reason besides cost |
|---|---|---|---|
| Credit-card transactions (YipitData, Earnest, Bloomberg Second Measure) | Spend on Databricks by companies in a card panel, monthly | ✓ | Poor coverage even if bought: Databricks bills through enterprise contracts and cloud marketplaces, which card panels barely see |
| Cloud marketplace and compute spend panels | How fast customers draw down committed cloud budgets on Databricks | ✓ | AWS, Azure and Google do not break out Databricks; Azure Databricks sits inside Microsoft's reported numbers |
| Technographics (BuiltWith, ZoomInfo) | Which large companies adopt or drop Databricks, and when | ✓ | None; the free substitute (certificate logs, below) failed its check |
| Certificate-log hostnames containing "databricks" (crt.sh) | New corporate deployments, monthly, from about 2018 | ✗ | Too noisy. Of 8,400 matching hostnames, about a quarter are Databricks' own domains and a fifth are cloud or hosting addresses; in a random sample of 40 of the remaining "company" names, only about 10 looked like real corporate deployments. The rest were Databricks country sites, Microsoft security proxies, squatted domains and test sites. Cleaning would need hand-made rules, which would shape the series |
| `databricks-sdk` downloads net of MLflow | General platform automation | ✗ | The subtraction is not stable. Since `mlflow-skinny` 2.15 (Jul 2024) every MLflow install pulls the SDK; after subtracting it and the known Databricks dependents, the remainder swings from 66% to 14% to 56% of SDK downloads within two years, and other dependents (Airflow and LangChain integrations) cannot be separated |
| Third-party job-post panels (Thinknum, PredictLeads) | Skill demand for Databricks across employers | ✓ | None; M6 (HN job posts) is the free substitute |
| Maven Central downloads | Java and Scala usage of Spark and Databricks libraries | Not available | Counts are shown only to package publishers, so not even a paid version exists |
| Reddit, Databricks Community forum | Practitioner volume and tone | ✗ | No free history: Reddit's API is restricted and Pushshift is gone; the community forum has no API for history |
| Glassdoor, Blind | Employee morale, sales-team execution, attrition | ✗ | No free API; scraping breaks their terms |
| LinkedIn headcount and tenure | Hiring pace, sales capacity, attrition | ✓ | Scraping breaks LinkedIn's terms. Company-disclosed headcount is already in the ground truth |
| Secondary-market prices (Forge, Hiive) | How investors price Databricks between rounds | ✓ | Measures expectations rather than revenue; disclosed rounds and tenders (D7) cover the same question |
| Mobile or foot-traffic geolocation | Physical activity at locations | ✓ | Irrelevant for an enterprise data platform. Download geography (D2) is the free alternative for where users are |

## 5. Selection rules (fixed before any comparison)

A model candidate is kept only if it passes all five:

1. **Mechanism.** Section 3 states a reason it should move with revenue.
2. **History.** At least 12 fiscal quarters after cleaning, so the backtest has enough origins.
3. **Comps test (stage 1).** For signals with a comp analogue: in the panel of Snowflake, MongoDB, Datadog, Elastic and Confluent (to Dec 2025), signal growth has the expected sign against reported revenue growth at the chosen lead in at least four of the five companies (three of four where a comp has no analogue). The transform (deflated YoY log growth or share of voice) and the lead (0, 1 or 2 quarters) are chosen here, once per signal family, and then frozen.
4. **Databricks fit (stage 2).** Using the frozen transform and lead, adding the signal to a growth-only baseline lowers rolling-origin out-of-sample error on the rebuilt run-rate growth in at least 70% of the 4,000 posterior draws.
5. **Not redundant.** If two kept signals correlate above 0.8, keep the one with longer history.

Further guards:
- **At most three signals enter the final model** (reasoning below). An equal-weighted composite of standardised kept signals is also tested, since equal weights cannot overfit.
- **All tests are reported**, including the number of candidates tried, so the reader can judge the risk of false positives.
- Every rejected candidate is listed on the dashboard with the rule it failed.

### Why at most three signals

The cap is an upper limit, not a target; the final model may use one or two.

- **Little data to fit.** The PyPI signals start in Aug 2021. After a year is lost to computing YoY growth, there are about 15 fiscal quarters (Q4 FY23 to Q2 FY27) where both the signal and the rebuilt growth exist. A common rule of thumb is at least 5–10 observations per estimated coefficient. A baseline with an intercept and lagged growth already uses two; three signals bring the total to five, about 3 observations each, already below that range.
- **Fewer test points.** In a rolling-origin backtest, the first 6–8 quarters are needed to fit the first model, which leaves only 7–9 quarters to score. Each extra signal makes the score noisier and easier to win by luck.
- **The signals overlap.** Most candidates measure the same thing, developer adoption, so the second and third add little new information while still adding estimation error.
- **Testing many signals produces chance winners.** With eleven candidates, one or two will look predictive on 15 points by chance. Capping the model and reporting every test limits that risk.
- **Explainability.** An investment reader can follow three named signals with stated mechanisms; a model with eight coefficients on 15 points cannot be checked by eye.

Two checks guard against the cap discarding real information: the equal-weighted composite of all kept signals, and a shrinkage model (ridge regression) that uses all kept signals but pulls their coefficients toward zero. If either beats the capped model out of sample, that is reported.


## 6. YouTube design (D5)

**Validation result (2026-12-05): upload counts are not usable, so YouTube is dashboard only.** We paged through two whole quarters of search results for "Databricks". The API's count estimate was 2,803 (Feb–Apr 2016) and 9,487 (Feb–Apr 2020), but paging stopped after 300 and 402 results, and only 12 and 86 of those mention Databricks in the title or description. The estimate is inflated, the matching is loose, and paging stops at a few hundred results, so neither number counts uploads. What remains useful is each quarter's top 50 videos by relevance: from 2020 almost all of them are about Databricks, and Databricks' own channel's share of them falls from about 40% to about 10%, i.e. outside creators now dominate.

The original design is kept below for the record.


**Upload counts over time.** The YouTube Data API search endpoint accepts a date window, so uploads can be counted month by month back to about 2015.
- **Method:** search "Databricks" (and "Snowflake" as the comp) for each month, page through results (up to about 500 per query), then fetch each video's details.
- **Quota:** the free quota is 10,000 units a day. A search page costs 100 units and a details call costs 1. A full monthly history for two names is about 2–3 days of quota, so collection starts as soon as a key exists.
- **Bias:** search returns a relevance-ranked sample, not every upload, and deleted videos are missing. Counts are therefore a lower bound with possible survivorship bias. Share of voice against Snowflake, collected the same way, partly cancels this.
- **Split:** Databricks' own channel is separated from third parties. Only third-party uploads count as an adoption signal, since Databricks' own uploads are marketing.

**Categories.** Each video is labelled from its title and description: product how-to or tutorial; review or comparison (for example "Databricks vs Snowflake"); certification or career; conference or news; other. A fixed keyword list does the first pass, so results are reproducible. A hand-checked sample of 100 videos measures its accuracy, and that accuracy is reported. A rising share of how-tos and certification videos would indicate hands-on adoption; a rising share of comparisons would indicate evaluation by buyers.

**Comment sentiment.** Comments are fetched for the top videos each month (1 unit per page of 100 comments), with their timestamps, so sentiment can be tracked over time. Method as in section 7.

**Needs from you:** a free YouTube Data API key added to `.env` as `YOUTUBE_API_KEY` (Google Cloud console → enable "YouTube Data API v3" → create an API key). I will not read `.env`; the collector reads the variable at run time.

## 7. Social sentiment design (D5, D6)

Applied to HN comments and YouTube comments that mention Databricks or a peer.

- **Polarity.** Positive / neutral / negative using VADER, a lexicon-based scorer. It is reproducible and free, and it handles short informal text. A hand-labelled sample of 200 comments measures its accuracy, which is reported next to the chart.
- **Frequent adjectives.** Adjectives are extracted with spaCy part-of-speech tagging, along with the noun or product they describe where the parse allows ("expensive cluster", "fast SQL"). We report:
  - the top adjectives per half-year for Databricks and for Snowflake;
  - the share of comments using a watch-list fixed now: *expensive, cheap, costly, complex, complicated, easy, fast, slow, reliable, buggy, overpriced, powerful*. Price words matter most for a consumption business, since a rising "expensive" share could foreshadow workload migration.
- **Role.** Dashboard only (D5, D6). Tone has no tested link to consumption revenue, and comment samples are small and skewed toward developers. Mention volume on HN (M7) is what goes to the model.

## 8. Feasibility checks (run 2026-12-05)

| Check | Result | Decision |
|---|---|---|
| Certificate-log hostnames (crt.sh public database, prefix search on "databricks") | Full history is available (8,400 distinct hostnames since 2014), but most matches are not company deployments: about 25% are Databricks' own domains, 18% cloud or hosting addresses, and only about a quarter of the remaining sample looked like real corporate deployments | **Rejected** (section 4) |
| `databricks-sdk` minus MLflow-driven installs (PyPI by version; `mlflow-skinny` dependency read from each release's metadata) | The dependency starts with `mlflow-skinny` 2.15 (Jul 2024) and SDK downloads triple that quarter. After subtracting `mlflow-skinny` 2.15+ and the known Databricks dependents (`databricks-connect`, `dbt-databricks`), the remainder is 66% of SDK downloads in Q2 2024, 14% in Q4 2024 and 56% in Q3 2026 | **Rejected** (section 4) |
| Confluent's SEC filings | Last 10-K covers the year to Dec 31, 2025; delisted (Form 25) on Mar 17, 2026 and deregistered (Form 15) on Mar 27, 2026 after IBM's acquisition | **Added** to the stage-1 panel through Dec 2025 only |
| YouTube Data API key | Works: a test search for "Databricks" returned results | Collection can start |

The checks used the crt.sh database, the public PyPI ClickHouse dataset, PyPI release metadata and EDGAR. They were exploratory: collectors in step 3b will save raw snapshots before any of these numbers is used.

## 9. Where results are shown

- **Markdown in the repo:** this file, the screening scorecard and memo drafts, since they are text that changes often and is cheap to revise.
- **Artifact (Tab 3):** charts and tables once a signal has passed or failed screening. Tab 3 will list **both** the signals selected and the candidates left out, each with its reason or the rule it failed. It will also state up front that the package uses free and public data only, and what that excludes (card panels, technographics, cloud-spend panels, secondary-market prices).

## 10. Extended protocol (written 2026-12-06, before any of it was run)

**Why.** Under the original protocol (sections 5 and 8), one signal passed. Three weaknesses in that test, not in the signals, are the likely reason:
- **Overlapping target.** Consecutive YoY values share three-quarters of their window, so last quarter's YoY predicts this quarter's well and leaves a signal little to explain.
- **Few test points.** Stage 2 scored only 8–13 Databricks quarters, and stage 1 checked only the direction of the relationship.
- **Thin signals.** Each was a single series.

This protocol adds a stronger test and two new signals. **The original results stand and stay on record next to the new ones.**

**A. Second target: sequential growth.** Our project rules name sequential net-new ARR as the primary momentum measure.
- **Databricks:** QoQ log growth of the quarter-end run-rate minus the peer average's QoQ log revenue growth (same peers as before).
- **Comps:** own QoQ minus the other comps' average QoQ, with quarters matched within 45 days.
- Absolute variants are tested against own QoQ. Features use QoQ growth for this target and YoY growth for the YoY target.
- No further seasonal adjustment: relative growth and peer shares partly cancel seasonality, and the baseline includes company intercepts.

**B. Panel forecast test on comps (primary evidence).**
- **Scope:** each family × variant × lead (0, 1, 2) × target (YoY, QoQ).
- **Rolling forecast:** pooled across Snowflake, MongoDB, Datadog, Elastic and Confluent, with rolling origins by calendar quarter. At each origin, fit on all company-quarters that ended before it and predict each company's quarter at the origin. The first origin needs at least 12 calendar quarters of training data.
- **Models:** baseline y_it = a_i + b·y_i,t−1 (a company intercept plus last quarter's value); the candidate adds c·x_i,t−lead. Both are fitted by OLS.
- **Pass rule:** pooled mean absolute error at most 0.98 × the baseline's, **and** lower error in at least 60% of the comps that have test points.
- **Choice:** among passing (variant, lead) pairs, the lowest error ratio is frozen per family and target.

**C. Databricks confirmation.**
- **Procedure:** the frozen specification is run through the same rolling test on the 4,000 rebuilt-revenue draws (section 5, rule 4), using the matching target.
- **Pass rule:** it must lower error in at least 50% of draws, i.e. it must not hurt in the median draw.
- **Why the bar is lower than the original 70%:** in this protocol the panel test is the primary evidence (about 80–100 forecasts against exact revenue), and the Databricks check only confirms the signal does not hurt on 8–13 estimated quarters.

**D. Composite adoption index** (tested in B and C as its own family).
- **Members:** each family's relative variant at the lead frozen in the original stage 1, plus the two new families (E) at the lead their own stage-1 run freezes. Original members: PyPI client-library share (pip), Wikipedia, npm, HN mentions, HN job posts.
- **No look-ahead:** each member's growth is standardised per company using its mean and standard deviation through the previous quarter (at least 8 quarters).
- **Index:** the average of the available members' standardised values, requiring at least 2 members. Equal weights only.

**E. New signal families.**
- **PyPI desktop installs (`pypi_desktop`).**
  - Downloads from Windows and macOS only, all installers. Continuous-integration servers run Linux, so desktop downloads stand for human developers.
  - Same seven client libraries and reference basket as before.
  - Variants: share of peers (sum), ratio to median peer, share of the basket.
- **SEC filing mentions (`sec_mentions`).**
  - **Measure:** the number of distinct companies whose filings mention the term, counted over a trailing four quarters and sampled at each quarter end.
  - **Forms counted:** 10-K, 10-Q, 8-K, S-1, S-4, 20-F, 6-K, 40-F, 424B4 and their amendments.
  - **Excluded:** the named company's own filings, and fund holding reports (N-PORT, N-CSR, 13F, which are not in the form list).
  - **Terms:**

    | Company | Search term |
    |---|---|
    | Databricks | "Databricks" |
    | Snowflake | "Snowflake" |
    | BigQuery | "BigQuery" |
    | MongoDB | "MongoDB" |
    | Datadog | "Datadog" |
    | Elastic | "Elasticsearch" |
    | Confluent | "Confluent Cloud" |

  - A company averaging fewer than 10 distinct mentioning companies per window is dropped from the family.
  - Variants: share of peers (sum) and ratio to median peer.
  - **Caveat:** a mention is not a purchase. It includes competitors, risk-factor language and IPO comparables.

**F. Unchanged:** at most three signals in the model; the redundancy rule (correlation above 0.8, keep the longer history); every test is reported; and the total number of tests across both protocols is stated on the scorecard.

## 11. Extended protocol, part 2 (written 2026-12-06, before either was collected)

Two more families, tested under exactly the rules of section 10 (stage 1 freeze, comps panel test with at least 3 comps, Databricks confirmation at 50%, membership of the composite).

**`pypi_basket`: wider package baskets per company (idea 5).** Each company's PyPI downloads are summed over its own client packages, instead of one package:

| Company | Packages |
|---|---|
| Databricks | `databricks-sql-connector`, `dbt-databricks`, `databricks-sqlalchemy`, `databricks-connect` |
| Snowflake | `snowflake-connector-python`, `snowflake-snowpark-python`, `dbt-snowflake`, `snowflake-sqlalchemy` |
| BigQuery | `google-cloud-bigquery`, `dbt-bigquery`, `pandas-gbq`, `sqlalchemy-bigquery` |
| MongoDB | `pymongo`, `motor`, `mongoengine` |
| Datadog | `ddtrace`, `datadog`, `datadog-api-client` |
| Elastic | `elasticsearch`, `elasticsearch-dsl` |
| Confluent | `confluent-kafka` |

- **Variants:** share of the seven baskets (pip only, and all installers), and ratio to the median basket (pip only).
- **Dependency double-counting.** An install of a package pulls in its dependency, which is downloaded too (`dbt-databricks` pulls `databricks-sql-connector`; Snowpark pulls the Snowflake connector), so baskets double-count some installs. This applies to every company alike and is accepted.
- `databricks-connect`'s 2023 rewrite is kept: it is one of four packages.

**`github_repos`: new public GitHub repositories mentioning each platform (idea 7).**
- **Source:** the GitHub search API (`/search/repositories`), counting repositories created in each calendar month, Jan 2015 to Nov 2026, whose name or description contains the term.
- **Terms:** "databricks", "snowflake", "bigquery", "mongodb", "datadog", "elasticsearch", "confluent".
- **Excluded:** repositories owned by each company's own GitHub organisations:

  | Company | Organisations excluded |
  |---|---|
  | Databricks | databricks, databrickslabs, databricks-industry-solutions, databricks-demos |
  | Snowflake | Snowflake-Labs, snowflakedb |
  | BigQuery (Google) | googleapis, GoogleCloudPlatform |
  | MongoDB | mongodb, mongodb-labs, mongodb-developer |
  | Datadog | DataDog |
  | Elastic | elastic |
  | Confluent | confluentinc |

- **Count bias:** counts are of repositories that still exist, so deleted repositories are missing; this applies to every company alike.
- **Variants:** share of the seven (sum) and ratio to the median peer.
- **Known noise:** "snowflake" also names ID generators and data-modelling patterns. It is not filtered further, because the rule is fixed before seeing the data.

## 12. Four-quarter-ahead test (written 2026-12-06, before it ran)

**Why.** Both earlier protocols ask whether a signal improves the forecast **one quarter ahead**. A slow-moving signal can fail that test because last quarter's growth already carries the same trend, and still tell us whether Databricks' growth gap over peers will **persist over the next year**. That is the investment question, and the 4-quarter test asks it directly. Kate approved it on 2026-12-06 along with the dashboard tiers.

**Target.** Relative YoY revenue growth four quarters after the forecast date, y_i,t+4:
- **Comps:** own YoY log revenue growth minus the average of the other comps (as in section 10).
- **Databricks:** YoY log growth of the rebuilt run-rate minus the average of Snowflake, MongoDB, Datadog and Elastic, for each of the 4,000 draws, through Q2 FY27.

**Information at the forecast date t.** Only y_i,t (the current relative growth) and the signal's YoY log growth x_i,t in the same quarter. No extra lead is searched.

**One specification per family (no search).**
- Each family uses the relative variant frozen in the original stage 1 (`screen_stage1_choice.csv`, kind = relative).
- Families with no frozen relative variant (Google Trends, PyPI baskets) use share of peers (sum), the primary variant.
- The composite is the equal-weight index of section 10D.
- dbt adapters and Stack Overflow have one public comp and cannot be tested.

**Models.** Baseline y_i,t+4 = a_i + b·y_i,t (company intercept plus current relative growth). The candidate adds c·x_i,t. Both are fitted by OLS.

**No look-ahead.** Rolling origins by forecast date t, in calendar quarters. Each fit uses only pairs whose target quarter (t+4) had ended by t. The first forecast needs at least 12 training pairs and 36 months since the first target quarter.

**Pass rule, comps (primary).** Pooled mean absolute error at most 0.98 × the baseline's, lower error at 60% or more of the comps with test points, and at least 3 such comps. These are the thresholds of section 10.

**Databricks check.**
- **Procedure:** the same models on the 4,000 draws, with the same no-look-ahead rule and at least 8 training pairs.
- **Pass rule:** lower error in at least 50% of draws.
- **Caveat:** Databricks has about 17 four-quarter pairs, so this check scores about 5 test points and is reported as indicative.

**What a pass means.**
- *A pass on both* earns the dashboard label "medium-term indicator: passes the 4-quarter test". The signal becomes eligible for the step 5 scenario narrative (bull, base, bear, and the year-ahead outlook). It does not enter the one-quarter point forecast.
- *A pass on comps only* is labelled "4-quarter evidence on comps only".
- *A failed signal* keeps the label "tracked, not predictive".
- Every result is reported. About 11 tests are run, and the count is added to the scorecard.

**Clarification after the first run (2026-12-06).** PyPI baskets have no plain share-of-peers variant (only pip and all-installer sums), so they use the pip sum, as the PyPI client signal does. This was decided before any basket result existed. Results are in `step3_screening.md`, section 6.

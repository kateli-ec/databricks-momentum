# Step 3b: customer-based signals (plan, written before any of it ran)

Written 2026-12-06, before any data below was collected or any result computed.

## Why this step

Step 3 tested eleven signal families against revenue growth. Most of them measure developer attention: downloads, mentions, searches. Two passed, both narrowly. None of them says *which customers* drive growth.

Revenue growth has four sources:
1. **New customers:** revenue from customers who were not customers a year ago.
2. **Existing customers spending more or less:** expansion and contraction.
3. **Churn:** customers who stop.
4. **Returning customers:** customers who left and come back.

Net revenue retention (NRR) combines 2 and 3, and a company's own disclosures can split growth into "existing" and "new". The signals we build should line up with these groups. We also prefer evidence from paying customers, then from free users likely to convert, over general attention.

## Principles

- **Source priority:** paying customers first; free users with a clear path to paying second; general attention last.
- **Validation:** check every new signal against what it claims to measure before testing it against revenue. A "new customers" signal must follow the customer counts the peers disclose. A "retention" signal must follow their disclosed NRR.
- **Pre-registration:** each rule below is fixed now. Changes after a first run are logged as clarifications in DECISIONS.md, with the reason, and may only remove passes.
- **Data:** free, public sources only, as in Step 3.

## Framework revision: segment the signals, not the customers (2026-12-06, before the SEC results)

**Conclusion.** Free public data cannot show which accounts pay, churn or are about to convert, so we do not assign customers to segments. Instead we start from the growth equation and assign each **signal** to the growth driver it most plausibly reflects. The company-level groups in Parts 2–3 are groups of public records (filers, employers, agencies), not of Databricks accounts. They are reported as one more signal, under the driver they reflect.

**Growth equation.** Growth = new customers + expansion − contraction − churn.

At the January 2026 disclosure, net retention was above 140% against total growth of about 68% (Part 1). Existing accounts therefore supplied at least 40 of the 68 points, roughly 60% of growth. That is why expansion signals get the most weight.

**Signal-to-driver map**

| Driver | Signals | Why |
|---|---|---|
| Acquisition (new customers) | Google Trends and Wikipedia interest; HN mentions; certification interest (Part 5, if it passes); Databricks go-to-market hiring; HN, SEC and federal *new* groups; PyPI desktop installs | Attention, trained practitioners and sales capacity come before a first contract |
| Expansion (existing customers spend more) | Client-library downloads, which are mostly Linux (servers and pipelines); dbt adapter downloads; SEC and federal *retained* groups; $1M+ and $10M+ customer counts | Production pipelines and large accounts are where spend grows |
| Contraction (customers optimise spend) | Watch item only: the peers' NRR trend, and Databricks' share of server downloads slowing | Consumption businesses slow down through customers optimising spend, not through cancellations; Snowflake 2023 is the case |
| Churn | SEC and HN *lapsed* groups, descriptive only | Rare for an enterprise platform and poorly observed |

**Splits within a signal.** PyPI downloads are split by operating system:
- **Linux (server and pipeline) installs** are nearly all client-library downloads, so the Step 3 client signal already stands for them.
- **Windows and macOS (laptop) installs** stand for individuals trying the product. This is the Step 3 desktop signal.

The split is a proxy: some laptops run Linux and some servers run Windows. No new collection is needed.

**Free-tier contamination.** Databricks launched a Free Edition in June 2025. From then on, some SDK and connector downloads come from users who do not pay, desktop installs most of all. Charts mark June 2025, and readings after it are treated with that caveat.

**Dropped from the frame.**
- "Left and came back": unobservable for an enterprise platform. The returned counts in Parts 2–3 are small and are reported only for completeness.
- "Free users with high conversion probability": unobservable. Desktop installs and certifications are the nearest free proxies, and are labelled as proxies.

**Rules unchanged.** Parts 1–6 run as written above. This section changes how results are grouped and presented, not any test.

## Part 1. Split growth into existing and new customers

**Identity used.** YoY revenue growth ≈ (NRR − 1) + new-customer contribution.
- NRR is revenue this year from customers who were customers a year ago, divided by their revenue a year ago. NRR includes churn.
- The new-customer contribution is revenue from customers added in the last year, as a share of year-ago revenue. It is computed as the residual.

**Data.**
- Databricks: the NRR, customer-count, $1M+ and $10M+ customer disclosures already collected in Step 2 (`research/step2_missing_disclosures.csv`, `data/ground_truth/arr_disclosures.csv`). YoY growth comes from the Step 2 rebuild draws.
- Peers: Snowflake, MongoDB, Datadog, Elastic and Confluent. Total customers, their large-customer tier and NRR, taken from the key-business-metrics text of each 10-Q and 10-K. Bounds such as "over 130%" are kept as bounds, not point values.

**Caveats fixed now.**
- NRR definitions differ by company: product revenue, ARR or subscription revenue; trailing or point-in-time.
- The residual is therefore approximate and is shown as a range wherever NRR is a bound.

**Output.** For each company and quarter: total growth, the existing-customer part, the new-customer part, and large-customer count growth.

**No test.** This part is descriptive. It answers "is acceleration coming from new or existing customers?" to the extent the disclosures allow. Where they cannot separate the two (Databricks has disclosed only a 140% floor since FY24), the write-up says so.

## Part 2. Customer groups from SEC filings

**Source.** The EDGAR full-text search hits already collected for seven platform terms (`data/processed/step3/sec_mentions_hits.csv`). For each hit, fetch the document and extract every sentence that contains the term.

**Relationship rule.** Each sentence is classified by keyword rules, checked in this order:

1. **Competitor:** `compet`, `rival`, `alternative to`, `versus`, `vs.`
2. **Customer (the filer uses the platform):**
   - `we use`, `we utilize`, `we leverage`, `we rely on`, `we adopted`, `we implemented`, `we deployed`, `we migrated`
   - `our … (platform|data|infrastructure|stack|warehouse|lakehouse) … (built|runs|hosted) on`
   - `subscription to`, `license from`, `licensed from`, `vendor`, `service provider`, `third-party providers such as`
3. **Partner:** `partner`, `partnership`, `alliance`, `integrat`, `certified`, `available on`, `marketplace`, `connector`, `invest`
4. **Other:** everything else. This covers generic risk factors, technology lists and unrelated uses of the word.

A filing is **customer** if any sentence is customer, and **partner** if any sentence is partner and none is customer.

**Classifier check.**
- A random sample of 60 customer-labelled sentences (fixed seed) is read by hand, and precision is reported.
- If precision is below 70%, the customer label is renamed "relationship" (customer or partner) and reported as such.

**Groups.** Each filing company belongs to a platform's group for the four quarters after a qualifying filing. The window is a year because most companies file one annual report.

| Group at quarter t | Definition |
|---|---|
| Active | had a qualifying filing in the four quarters ending t |
| New | active at t, with no qualifying filing ever before that window |
| Retained | active at t and active at t − 4 |
| Lapsed | active at t − 4, not active at t |
| Returned | active at t, not active at t − 4, but active at some earlier time |

**Primary qualifying filing:** customer. If Databricks averages fewer than 10 active customer filers over FY24–FY27, the primary becomes customer-or-partner. This is fixed now, so the choice does not depend on results.

**Metrics.**
- New-company share: Databricks' new filers over all seven platforms' new filers. This is relative, like Step 3.
- Retention rate: retained over active at t − 4.
- Active share.

## Part 3. Customer groups from HN job posts and federal contracts

**HN "Who is hiring".**
- The employer is the first field of each post (text before the first "|"), normalised to lower case with punctuation stripped.
- An employer is active for a platform in a quarter if any of its posts that quarter name the platform. The window is four quarters, as in Part 2.
- Groups, metrics and the minimum-count rule are as in Part 2.
- Source: the raw threads already saved in Step 3.

**Federal contracts (USAspending).**
- Search by keyword for each platform: Databricks, Snowflake, MongoDB, Datadog, Elastic and Confluent. Use contract award types A–D from FY2015, matching the Step 3 Databricks collector.
- The customer unit is the awarding sub-agency.
- Groups are as in Part 2, and each group also carries obligated dollars.
- Awards to resellers count, because the buyer is the agency.

## Part 4. Validation

**4a. Does each signal measure what it claims? (comps only)**

Yardsticks, from Part 1 data:
- Customer growth: YoY log change in total customers.
- Large-customer growth: YoY log change in the large-customer tier.
- NRR level: exact values only.

Pairs tested:
- New-company count (trailing four quarters, YoY log of count + 1) against customer growth and large-customer growth.
- Retention rate against NRR.
- Active-count YoY against customer growth.

Rule:
- Use fiscal-year-end quarters only, so that yearly windows do not overlap.
- Pooled Spearman correlation across comps of at least 0.3, and a positive correlation at 3 or more comps that each have 4 or more points.
- A signal that fails 4a is reported as not measuring its customer group. It is still tested in 4b, but labelled accordingly.

**4b. Does it improve the revenue forecast?** Same protocols as Step 3, unchanged:
- Extended comps panel test: YoY and QoQ targets, leads 0–2, ratio ≤ 0.98, better at ≥ 60% of ≥ 3 comps.
- Databricks confirmation: ≥ 50% of draws.
- 4-quarter test: as in step3_candidates.md §12.

Specifications: for each source (SEC, HN, federal), new-company share and active share, both relative. Retention rate is tested only in 4a, because it has no peer-relative form. Every test counts toward the Step 3 total.

**4c. Databricks plausibility check (descriptive).** Plot each Databricks group series against its disclosed customer milestones: 5,000 (Jan 2021) → 10,000 (Jul 2023) → 15,000 (2025) → 20,000 (Oct 2025), plus the $1M+ and $10M+ counts. Report whether they move together. No pass or fail, because the disclosures are rounded floors.

## Part 5. New free-to-paid and new-customer sources (stretch)

Each source is probed first. It is collected only if all three hold:
- free history back to at least 2021;
- coverage of Databricks and at least three peers;
- no login required.

Candidates:

1. **Certification badges (Credly).** Databricks, Snowflake, MongoDB, Datadog, Elastic and Confluent issue certifications through Credly. Badge counts track trained practitioners, the people closest to a paid deployment. History would come from the Internet Archive.
2. **Customer-story pages.** Each vendor publishes named customer case studies. A new story is a new or expanding paying customer. History would come from the vendors' sitemaps and archived snapshots.
3. **Databricks Asset Bundle files on GitHub.** `databricks.yml` is the deployment file for production Databricks jobs. Repositories that contain it, with their commit history, show organisations starting, continuing and stopping production use. There is no peer equivalent, so this is a Databricks-only exhibit.

Sources that pass the probe go through Part 4. Sources that fail are listed with the reason.

## Part 6. Cost structure of the comps (added 2026-12-06, before any comparison was written)

**Why.** Growth means more at a given cost. Sales-and-marketing spend is what acquiring and expanding customers costs. Gross margin shows what serving them costs, and is where AI products weigh on Databricks.

**Data.**
- Comps: SEC XBRL company facts already saved in Step 1 (`data/raw/edgar/2026-12-05/`), values as filed. Every fiscal year plus the trailing 12 months to the latest quarter.
- Lines: revenue, cost of revenue, gross profit, R&D, sales and marketing (S&M), G&A, operating income, stock-based compensation (SBC), operating cash flow, capital expenditure.
- Databricks: only what it has disclosed. Subscription gross margin above 80% through FY25; overall gross margin about 74% in FY26 per press reports of investor materials; positive free cash flow over trailing 12 months since July 2025. No operating-expense breakdown.

**Measures.**
- Gross margin; R&D, S&M and G&A as a share of revenue.
- GAAP operating margin.
- Operating margin excluding SBC: an approximation of the companies' non-GAAP figure, which also excludes other items.
- Free-cash-flow margin: operating cash flow minus capital expenditure.
- Sales efficiency: revenue added over the year divided by prior-year S&M.

**Comparison at equal scale.** Growth and margins of each comp in the year its revenue was closest to Databricks' latest run-rate. This compares companies at the same size rather than the same date.

**No test.** Part 6 is descriptive context for the memo and the dashboard.

## Considered and not done

| Idea | Why not |
|---|---|
| Revenue by individual customer | Not public for a private company |
| Card-spend, cloud-spend and technographic panels | Paid; listed in Step 3 |
| Free Edition or trial sign-ups | Not disclosed; no public proxy with history |
| G2, TrustRadius and Gartner Peer Insights reviews | Scraping breaks their terms; no free API |
| LinkedIn employer skills, Glassdoor | Terms forbid scraping |
| Company job boards (Greenhouse, Lever) scanned across many employers for platform skills | Public but current only, with no history to validate against; noted as a possible live monitor |
| Cloud marketplace listings and reviews | Few reviews, no history, and private offers are invisible |
| Reddit, Databricks Community forum | No free history (Step 3) |

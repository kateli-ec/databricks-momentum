# Step 4 close-out: from the analyst dashboard to the final deliverables

From here on the end goal is two deliverables: the nine-slide deck and an investor-facing dashboard with predictions. This note lists what each needs, what we already have, and what is still open. Status words: **Ready** (exists and is checked), **Adapt** (data exists, the chart does not), **Gap** (needs new data or work), **Step 5** (comes from the forecast), **Conflict** (the draft asks for something our results argue against).

## 1. Two dashboards

**Recommendation: agree, with separate artifacts.**

- **Analyst dashboard:** the current artifact (tabs 1–3). It holds all the evidence, including failures, the archive and the method. It is the audit trail behind every claim.
- **Investor dashboard:** a new artifact with the seven pages in the draft. It shows only what made the cut, answer first, and draws on the same datasets.

**Why separate.** An investor should not have to read past 529 tests to find the forecast, and an analyst should not lose the record of what failed. Both read the same data files, so a number cannot differ between them.

**Build after Step 5, but start the pages that do not depend on it.**
- Momentum and Forecast need the forecast.
- Adoption, Product mix, Competition and Go-to-market can be built now.

## 2. Where the draft conflicts with our results

| Draft asks for | What we found | Proposal |
|---|---|---|
| A composite signal index against run-rate growth (slide 1, Momentum) | The equal-weight composite was tested and is worse than the baseline (Step 3, extended protocol). Showing it as the lead exhibit would contradict our own evidence. | Lead with the forecast fan chart against disclosures. Show the two passing signals beside run-rate growth, labelled "at the margin". |
| Downloads deflated by total PyPI (Adoption) | Total PyPI grew about 40-fold from automation. Deflating by it shows Snowflake falling while its revenue grew 43%. | Deflate by the peer group: Databricks' share of the seven client libraries. This is the measure that passed. |
| Search and certification interest (Adoption, slide 4) | Google Trends fails every test, and every topic falls after August 2026. Credly has no issued counts, and its terms forbid automated collection. | Drop certification. Keep search as context only, or leave it out. |
| "[Top signal] leads revenue by [k] quarters" (slide 5) | The passing one-quarter signals are same-quarter (lead 0) nowcasts. Only desktop installs show a lead, of 4 quarters, and the Databricks check has a single test point. | Say "nowcasts the current quarter", with desktop installs as the one year-ahead indicator. |
| "Sign held for every held-out company" (slide 5) | Our rule is "better at 60% or more of at least 3 comps". npm held at 4 of 5. | Report the count (4 of 5), not "every". |
| Watch threshold "Linux installs below x% for two months" (slide 8) | Our early-warning rules are on shares, set before the data was seen, and do not yet include Linux. | Use the registered rules. Add a Linux rule only if it is written down before we look at the data. |
| Repository link (appendix) | The repository is private. | Offer a rebuild-steps slide, or share access on request. |

## 3. Deliverable map

### Deck

| Slide | Needs | Status | Source today |
|---|---|---|---|
| 1 The call | Bear, base and bull run-rates for Oct 2026, Jan 2027 and Jul 2027, with YoY and net-new; three reasons; a confidence line | Step 5 | Nowcast for Oct 2026 and Jan 2027 (tab 2h); no Jul 2027 or scenarios yet |
| 2 What we know | Four floors and their stated growth; net-new bars; "October comparison is hard" | Ready (Adapt) | Tab 2b path and 2c net-new, currently two charts; merge into one for the deck |
| 3 How it makes money | Growth equation tree, existing share, product lines | Ready (Adapt) | Tab 3a split, 3a large customers, tab 1b product lines, tab 2f segments; the tree is a new drawing |
| 4 Drivers to signals | Driver map; two-panel comp contrast (ecosystem vs workload signal against revenue) | Map ready; contrast Gap | Tab 3c map; contrast data exists (features_quarterly_comps) but is not drawn |
| 5 Signals that earned a place | Four tests, ranking table, rejected signals, number tested; comps scatter | Ranking ready; scatter Gap | Tab 3d evidence, 3g scorecard, 3h archive; scatter not drawn |
| 6 What signals say now | Live walk of Momentum, Adoption, Product mix, Competition; three findings | Gap (investor pages) | Pieces across tabs 1 and 3 |
| 7 Forecast | Method, out-of-sample error against three baselines, scenarios, three assumptions | Step 5 | – |
| 8 What would change the view | Two or three indicators with thresholds; the base case's October figure | Partly ready | Early-warning rules (3f); October base case is Step 5 |
| 9 Limits and paid data | Limits; ranked paid-data list | Limits ready; ranking Gap | Review page section 10; tab 3h "sources left out" (has no priority or "question it settles" column) |

Two checks on the draft's numbers against the ground truth:
- The four floors, the stated growth, ">140% retention", $1M+ customers up about 54%, warehousing above $1.5B growing over 100%, AI above $1.4B (January 2026) and Lakebase above $100M all match `arr_disclosures.csv`.
- "Holding 80% growth needs about $8.6B" and "sequential pace gives about $7.9B" are computed on the floors. The pre-registered nowcast, which rebuilds the path above the floors, has a median of $8.53B for October 2026 (80% interval $8.08–8.99B). The deck should say which basis it uses.

### Investor dashboard pages

| Page | Chart | Status | Notes |
|---|---|---|---|
| Momentum | Run-rate with disclosure markers and net-new bars | Adapt | From tab 2 |
| Momentum | Signal index against growth | Conflict | See section 2 |
| Momentum | Scorecard: latest, three-month change, direction, threshold | Adapt | Early-warning table exists; three-month change not computed |
| Adoption | Customer tooling, deflated | Adapt | Use peer share (section 2) |
| Adoption | Linux vs macOS/Windows split | Gap | Only databricks-sql-connector has a system split, and only for Windows and macOS. Needs a Linux pull for databricks-sdk, databricks-sql-connector, dbt-databricks and peer equivalents, from the same public ClickHouse |
| Adoption | Downloads by country group | Adapt | Data exists for four Databricks packages from 2021; peers not pulled |
| Adoption | Search and certification interest | Conflict | See section 2 |
| Product mix | AI, SQL, Lakebase package growth, indexed | Adapt | AI packages: agents (2024), vectorsearch (2023), langchain, ai-bridge, openai, mcp (2025), mlflow. SQL: sql-connector, sqlalchemy, dbt-databricks. No Lakebase package: use the disclosure markers only |
| Product mix | Each line's share of Databricks downloads | Adapt | Same data |
| Product mix | Segment run-rates as markers | Ready | Tab 1 segments |
| Competition | Connector shares (Databricks, Snowflake, BigQuery) | Ready | sig_series pypi |
| Competition | dbt adapter share | Ready | sig_series dbt |
| Competition | Peer and hyperscaler growth | Ready | Tab 1 competitor table |
| Go-to-market | Roles by function, by region | Ready | One snapshot |
| Go-to-market | Sales share of open roles | Adapt | Same snapshot |
| Forecast | Fan chart, scenarios, backtest, ranking table, scatter | Step 5 (scatter Gap) | – |
| Data and methods | Sources, refresh, coverage, cleaning, limits | Adapt | Scattered across tab 2i, research notes and the review page; needs one page |

## 4. What is still open for Step 4

1. **Live check of tab 3.** The dashboard's own check says "not_shown"; it has only been rendered locally.
2. **Your review of tab 3** (section 5).
3. **Analyst dashboard reorientation.** Add a "What we know and where it goes" section at the top of tab 3 that lists each finding, its confidence and the slide it feeds (the deck map above, in dashboard form).
4. **Gaps that need no new decision and do not depend on Step 5** (proposed build, in order):
   1. Linux split pull and Adoption charts.
   2. Product mix series.
   3. The comp contrast and the comps scatter.
   4. A paid-data priority table.
   5. The sales share of open roles.
   6. One Data and methods page.
5. **Decisions for you:** the six conflicts in section 2.

## 5. What to review in the analyst dashboard (tab 3), in order

1. **3a growth split.** Is "existing customers drive growth" stated with the right confidence, given that Databricks' retention is a floor? Is the 168–178% inference acceptable to show, labelled as an inference?
2. **3b costs.** The peer table is from XBRL, as filed. The Databricks margin figures are press reports of investor materials. Decide whether press-reported figures belong in an investor deliverable.
3. **3c driver map.** Do you agree with each signal's driver? This map becomes slide 4.
4. **3d expansion signals.** The two passing signals, and the wording "at the margin".
5. **3e acquisition and company groups.** Is the reason for not using the SEC pass (fund stakes) convincing to a skeptical reader?
6. **3f contraction watch.** The early-warning statuses: desktop, dbt and HN mentions are at Watch. Decide whether any of them belongs on slide 8.
7. **3g test counts.** 412 tests used to choose, 529 in all. This is the "we did not fish" number for slide 5.
8. **3h archive.** Is anything archived that you want back in the main story?

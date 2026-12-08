# Step 3b results: growth drivers, customer groups and cost structure

Rules: `research/step3b_customer_plan.md`, committed before any of this ran. Dashboard: Tab 3. Every figure comes from `data/processed/step3b/`.

## Summary for the investment team

- **Existing customers drive most of Databricks' growth.**
  - In January 2026, net revenue retention (NRR) above 140% supplied at least 40 of its 68 points of growth.
  - At every comp with exact or near-exact disclosures, new customers have added only 3–6 points a year since 2024.
  - Databricks' $1M+ customers grew 54% in the year to July 2026, against 32% at Snowflake and 10–20% at the other comps.
  - Read together, the acceleration to 83% looks driven by existing customers spending more. If new customers add a peer-like 5–15 points, retention would be about 168–178%. This is an inference: Databricks has disclosed only "above 140%" since FY24.
- **The growth is not bought with unusual cost.** Databricks grows about twice as fast as Snowflake, the only comp at its scale, while reporting positive free cash flow.
  - Its gross margin (about 74% in FY26, by press reports) sits within the comps' 67–80% and is falling as AI products grow.
  - The comps spend 27–51% of revenue on sales and marketing. Databricks does not disclose its own.
- **Free customer-level data does not improve the forecast.** Four sources of company groups were built and tested: SEC filings, Hacker News employers, federal agencies and published customer stories.
  - Only one tracks the comps' disclosed customer growth: HN employers.
  - None improves the Databricks forecast robustly.
  - The forecast therefore stays on revenue momentum and peer growth, with the two Step 3 expansion signals at the margin.
- **What to watch.** Consumption businesses slow down through existing customers optimising spend. Snowflake's NRR fell from 178% to 131% in 2022–23 while its new-customer contribution barely moved. For Databricks, the watch items are any retention disclosure below 140% and a slowdown in its share of server and pipeline downloads.

## Framework: signals by growth driver

**Conclusion.** We segment *signals*, not customers. Free data cannot show which accounts pay, churn or convert.

**Approach.** Growth = new customers + expansion − contraction − churn. Each signal is assigned to the driver it most plausibly reflects (Tab 3, section 3c):
- **Expansion:** client and pipeline downloads (mostly Linux), dbt adapters, retained company groups, and large-customer counts.
- **Acquisition:** search interest, desktop installs (Windows and macOS: individuals trying a product), sales hiring, and new company groups.
- **Contraction:** a watch item only.
- **Churn:** descriptive only.

**Dropped.** The "left and came back" and "likely to convert" groups were dropped as unobservable.

**Free tier.** Databricks' Free Edition, launched June 2025, contaminates downloads after that date, desktop installs most of all.

## Part 1. Growth split: existing versus new customers

**Conclusion.** Most growth comes from existing customers, at every comp and, within its bounds, at Databricks.

**Approach.**
- YoY growth ≈ (NRR − 1) + new-customer contribution; the second term is the residual.
- Comps: NRR, customer counts and large-customer counts come from all 143 10-Qs and 10-Ks (`src/collectors/peer_kpis.py`). Each value is kept as stated (exact, approximately, floor or ceiling), with its quote and URL.
- Databricks: growth comes from the 4,000 Step 2 draws.

**Result.** Medians since January 2024:

| Company | YoY growth | From existing customers | From new customers | New share of growth | NRR basis |
|---|---|---|---|---|---|
| Databricks | 59% | ≥ 40 pts | ≤ 19 pts | ≤ 33% | floor ("above 140%") |
| Snowflake | 31% | 26 pts | 4 pts | 14% | exact |
| Datadog | 28% | ≥ 20 pts | ≤ 15 pts | ≤ 44% | mostly floors |
| MongoDB | 23% | 20 pts | 3 pts | 14% | approximate from Jul 2024 |
| Confluent | 23% | 17 pts | 6 pts | 29% | exact from Jun 2024 |
| Elastic | 17% | 12 pts | 6 pts | 32% | approximate |

- **Databricks over time.** The new-customer part is at most 14 points in July 2025 and at most 28 in January 2026.
- **Large customers, year to the latest quarter:**
  - Databricks: $1M+ customers from 650 to 1,000 (+54%).
  - Snowflake: 688 to 906 (+32%).
  - Datadog: +20% ($100k+); MongoDB and Elastic: +14%; Confluent: +10%.
  - Databricks' $10M+ customers rose from about 50 (April 2025) to more than 100 (July 2026).

**Caveats.**
- NRR definitions differ. Snowflake uses trailing-12-month product revenue. MongoDB, Datadog and Confluent use ARR. Elastic uses annualized spend.
- Datadog changed to a trailing-12-month basis in 2023.
- MongoDB (FY19) and Elastic (FY26) changed or broke their customer counts.
- Databricks' counts are rounded floors from press releases.

## Part 2. SEC filings: companies naming a relationship

**Conclusion.** Databricks now accounts for the largest share of new public-company relationships among the seven platforms. The signal does not reliably improve the forecast.

**Approach.**
- Sources: the 3,498 documents behind the Step 3 EDGAR search hits; 3,492 were fetched.
- Every sentence naming a platform was classified by keyword rules fixed in advance: competitor, customer, partner or other.
- **Hand check.** Only 27 of 60 sentences labelled "customer" were real use (45%, against a 70% bar). Databricks also averaged only 3.5 active customer filers. As pre-registered, the measure became "relationship": customer or partner.
- Each filing company is active for a year after a qualifying filing.

**Result.**
- Databricks went from 2 active relationship filers (FY20) to 38 in the year to October 2026.
- That is 35% of active filers across the seven platforms and 43% of new ones.

## Part 3. HN employers and federal agencies

**Conclusion.** HN employers are the one company-group source that tracks the comps' customer growth. Federal agencies carry too much keyword noise to use.

**HN "Who is hiring".**
- Approach: 95,362 posts; the employer is the first field of each post.
- Result: Databricks has 13–17 active employers a year, 6–8% of employers naming any of the eight platforms in 2025–26, up from about 1% in FY21.

**Federal contracts (USAspending).**
- Approach: the customer unit is the awarding sub-agency.
- Result: Databricks had 9 active agencies in FY27, with $70M of new-agency obligations, of which $57M is one DHS award.
- Noise, from a hand check of 30 awards per keyword:
  - "Elastic" is about 97% unrelated (bandages, gloves), and its download hit the API's 10,000-award cap.
  - About 40% of "Snowflake" awards are unrelated.
  - Datadog and MongoDB were 100% the software; Confluent 90%.

## Part 4. Validation

**Conclusion.** One of 16 customer-metric checks passes. The revenue tests are as follows:
- 7 of 48 comps panel tests pass.
- Both SEC specifications pass the Databricks check.
- The two customer-story specifications fail the Databricks check.
- None of 8 year-ahead tests passes.

No new signal enters the forecast.

**4a. Does each source track the comps' customer metrics?**
- Approach: annual, non-overlapping fiscal years. A pass needs a pooled rank correlation of at least 0.3 and a positive one at 3 or more comps.
- Result: only HN active employers against customer growth passes (0.32, positive at 4 of 5 comps).
- Near misses: SEC active filers (0.29) and federal active agencies (0.28).
- Customer stories show no relationship.

**4b. Does it improve the revenue forecast?** Same protocols as Step 3, unchanged.

| Source | Comps panel (best) | Databricks draws improved | 4 quarters ahead | Outcome |
|---|---|---|---|---|
| SEC relationship, active share | 0.948, 3 of 4 (lead 2, YoY) | 76% (13 quarters) | 1.082 | Passes as registered; not used (below) |
| SEC relationship, new share | 0.967, 3 of 4 (lead 2, YoY) | 62% (8 quarters) | 1.031 | Passes as registered; not used (below) |
| Customer stories | 0.958, 4 of 5 (lead 0, YoY) | 13% | 1.044 | Passes on comps, fails Databricks |
| HN employers | 0.998 at best | not reached | 0.999 | Fails |
| Federal agencies | 0.990 at best | not reached | 1.042 | Fails |

For customer stories, the new and active series are identical because each story appears once.

**Why the SEC pass is not used.**
- A diagnostic, not used to choose, treated partner sentences matched only by the word "invest" as "other". Those are funds, SPACs and holding companies reporting stakes in Databricks.
- With them removed, no SEC specification passes. The best ratio is 0.985 against a 0.98 bar.
- Those stakes track Databricks' fundraising, not its customers, and the signal narrowly misses the 4a customer-growth check.
- Declining to use a pass is the conservative direction.

**Why customer stories are not used.**
- Databricks roughly tripled its story output from 2024 (142 new stories in 2024 against 49 in 2023).
- That is a marketing change, and it breaks the comps relationship for Databricks.

**Tests.**
- Step 3b adds 76 tests used to choose: 16 + 48 + 4 + 8.
- With Step 3, that makes 412 used to choose, 529 including diagnostics.

## Part 5. New sources

| Source | Probe result | Use |
|---|---|---|
| Certification badges (Credly) | Fails: Databricks issues certifications on its own Accredible site; no issued counts on Credly pages; Credly's terms forbid automated collection | Archived |
| Customer-story pages (Internet Archive) | Passes: all six vendors, history from 2018–19; dated by first capture; crawl bursts flagged | Tested (Part 4); shown as an exhibit |
| Databricks Asset Bundles on GitHub | Fails the history rule (format from 2023; no peer equivalent); 5,765 files found, public repositories only | Databricks-only exhibit |

## Part 6. Cost structure

**Conclusion.**
- Databricks' cost disclosures are thin, but what it has said is consistent with peer-like margins and better growth.
- Every comp has cut sales and marketing as a share of revenue as growth slowed.

**Approach.**
- Data: SEC XBRL company facts, as filed: every fiscal year plus the trailing 12 months (TTM).
- Operating margin excluding stock compensation approximates the companies' non-GAAP figure.

**Result, latest period:**

| Company | Period | Revenue | Growth | Gross margin | S&M | R&D | GAAP op. margin | Op. margin ex SBC | FCF margin |
|---|---|---|---|---|---|---|---|---|---|
| Snowflake | TTM Oct-26 | $5,957M | 36% | 67% | 40% | 37% | −19% | 9% | 21% |
| Datadog | TTM Sep-26 | $4,278M | 33% | 80% | 27% | 43% | 2% | 22% | 26% |
| MongoDB | TTM Oct-26 | $2,936M | 27% | 73% | 35% | 28% | 1% | 20% | 23% |
| Elastic | TTM Oct-26 | $1,875M | 16% | 76% | 40% | 24% | −1% | 16% | 20% |
| Confluent | FY2025 | $1,167M | 21% | 74% | 51% | 41% | −33% | 1% | 3% |

**Databricks.**
- Subscription gross margin above 80% through FY25 (company statements).
- Overall gross margin about 74% in FY26 against an earlier plan of 77% (press reports of investor materials). The CEO said in June 2026 that it will go lower.
- Positive free cash flow over the trailing 12 months since July 2025.

## Archive: tried, not used, and why

Kept in Tab 3, section 3h, so the record is complete:

| Item | Why it was set aside |
|---|---|
| Wikipedia, Google Trends, HN mentions | Fail every forecast test; attention, not spend. HN mentions keep an early-warning status |
| HN job-post share (all posts) | Replaced by employer groups |
| Federal awards ($ by quarter) and federal agency groups | Lumpy; keyword noise; no test passes |
| SEC "customer" label | 45% precision in the hand check |
| SEC all-mentions share | Replaced by relationship groups |
| Composite adoption index | Worse than the baseline |
| Absolute download and activity counts | Measure the platform, not the vendor |
| Retention rate of company groups vs NRR | Only Snowflake reports exact NRR; no source passes |
| Credly badges | No counts; terms |
| Customer stories and Asset Bundles as forecast inputs | Fail the Databricks check, or untestable |

## Considered and not done

- Revenue by individual customer: not public.
- Free Edition or trial sign-ups: not disclosed.
- Review sites (G2, TrustRadius, Gartner Peer Insights), LinkedIn and Glassdoor: terms forbid scraping.
- Company job boards scanned across employers: current only, no history.
- Cloud marketplace listings: few reviews; private offers are invisible.
- Card, cloud-spend and technographic panels: paid (Step 3).

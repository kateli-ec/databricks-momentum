# Step 2: Databricks disclosures missing from ground truth

Companion to `step2_missing_disclosures.csv` (63 rows). Every value was seen on the cited page and is quoted word for word. The searches ran on 2026-12-05, between 20:20 and 20:55 UTC; `retrieved_at` records 20:35Z for every row. Nothing in `data/ground_truth/arr_disclosures.csv` was changed. The CSV only proposes additions.

Source types:
- `company`: Databricks press releases.
- `press`: journalists, including executive quotes relayed by the press.
- `third_party`: Sacra, SaasRise and Microsoft. Microsoft is tagged `third_party` because it is not Databricks, but its statements are primary statements from Microsoft.

## 1. Net revenue retention
- **CY2021:** >150% (Bloomberg via TechCrunch, Feb 2022).
- **FY24 (Jan-24):** "net expansion rate" of 140% (TechCrunch, Mar 2024). CNBC (Jun 2024, from the CFO) has ">140%" for the same year.
- **FY25:** >140% (CNBC, Jun 2025).
- **Company releases:** ">140%" in Q2 FY26 (Sep-25), Q3 FY26 (Dec-25) and Q4 FY26 (Feb-26).
- **Aug-2026 (Q2 FY27) release:** no NRR figure, the first release since Sep-25 without one.
- **Not found:** no NRR figure before 2021 and no exact (non-floor) value after FY24.

## 2. Customer counts
- **Total customers:**
  - ~500 in 2017.
  - 5,000+ in Feb and Aug 2021.
  - 7,000+ at the end of 2021.
  - 9,000+ in Feb 2023.
  - 10,000+ in Q2 FY24 (company release).
  - 15,000+ in Jun/Aug 2025.
  - 20,000+ from Dec 2025 to Nov 2026.
- **Conflict:** the live Sep-8-2025 release says 20,000+, but Reuters the same day and the Aug-19-2025 release say ~15,000. The boilerplate on the live page was probably edited later.
- **Customers above $10M:**
  - "Nearly 50" in Jun 2025 (CNBC, from the CFO).
  - >70 in Feb 2026 (company).
  - >100 in Aug 2026 (company).
- **Transactions above $1M:** 221 in the Jan-2024 quarter (CFO via CNBC). These are transactions, not customers.
- **Not found:** no count of customers above $100K at any date, and no count of customers above $1M before Sep-2023.

## 3. Recognized revenue
- **FY2021, FY2022 and FY2026 recognized revenue: not found.** Fortune's "By 2021, revenue had grown to $600 million" looks like ARR relabelled as revenue.
- **FY26 forecasts:**
  - "$4 billion in revenue for its fiscal year ending in January", up 50% (TipRanks, Sep 2025). The underlying source is the WSJ; the Seeking Alpha page returned 403. Reuters described the same $4B as an annualized run-rate.
  - "Expected sales of $4.1 billion next year" (SiliconANGLE citing Reuters, Nov 2025). "Next year" is ambiguous.
- **Quarterly revenue growth:** >60% in Q4 FY23 (TechCrunch, company said).
- **Not found:** no half-year or quarterly recognized revenue levels.

## 4. Run-rate and growth for quarters we lack
- **Q3 FY25 (Oct-24):** "Growing over 60% year-over-year in the third quarter ended October 31, 2024" (company). No run-rate level was given.
- **2017:** $21.9M ARR (Fortune, from the pitch deck).
- **Q2 2022 conflict:** Fortune says the company "crossed a 70% annualized growth rate" at $1B. The ground truth row uses TechCrunch's ~80%.
- **No figure found for:**
  - Q1 FY26 (Apr-25). The nearest is the CNBC Jun-2025 forecast already in the ground truth.
  - Q1 FY27 (Apr-26). The nearest is $6.9B on Jun-16-2026, already in the ground truth.
  - Q4 FY25 actual (Jan-25). Only the Dec-24 expectation of ">$3B" exists; no release confirmed that it was crossed.
  - Q2 FY25 actual (Jul-24).
  - Q3 FY24 and Q4 FY24 run-rates. For Q4 FY24 the only statement is qualitative: TechCrunch says the company had its "best ever quarter in bookings terms".
- **2019 release check (Wayback):** the subhead reads ">2.5x YoY ARR growth; Exceeded $200M Revenue Run Rate During Q3 2019", which confirms the existing ground truth row.

## 5. Oct 1 to Dec 5, 2026: Q3 FY27 has NOT been disclosed
- **No Q3 FY27 (quarter ending Oct-31-2026) run-rate has been disclosed as of 2026-12-05.**
  - The Databricks press-release sitemap has no new financial release after Aug-13-2026.
  - Every article in the window repeats the August ">$7B, >80%" figure.
  - Last year the Q3 figure came out on Dec-16, so a mid-December release would fit the pattern.
- **Latest dated articles found:**
  - Techzine (Dec-3-2026): "previously announced ... revenue run-rate ... had exceeded $7 billion".
  - Stock Analysis (Dec-2-2026), summarising Bloomberg.
- **New items in the window:**
  - **Valuation talks:** WSJ (Nov-20) reported early talks at ~$225B. Bloomberg (Dec-2) reported $2–3B at a $232B pre-money valuation, with TPG negotiating to lead.
  - **All-In podcast (Nov-17), Ghodsi:** "$7 billion plus", growing "70% to 80%", and he wants "way over 100". This is a softer growth range than the release's >80%. It comes through secondary summaries (FounderList, The Next Web); I did not find a verbatim transcript line.
  - **Company releases:** Canada business up ">125% over the past two years" (Nov-17). The EMEA ($3B investment, Nov-11) and Netherlands ($500M, Nov-10) releases carry no company revenue figures.

## 6. Gross margin, FCF and revenue by cloud
- **Subscription gross margin:**
  - 80%+ in 2020 (company email to TechCrunch).
  - 85% non-GAAP in Q2 FY24 (company).
  - >80% in FY24 (TechCrunch; CNBC from the CFO).
  - >80% non-GAAP in Dec-24 (company).
- **Margin decline:**
  - Nov-2025: total gross margin "falling ... to 74%" against a 77% plan. The Information reported this via SiliconANGLE; it is what Databricks told investors.
  - Jun-2026: Ghodsi declined to give a number and said it "will go lower".
  - SaasRise says "mid-70%", with no source named (third party).
- **Free cash flow:**
  - Expected positive in Q4 FY25 (Dec-24).
  - FY25 was "close to" FCF-positive (CFO, Jun-25).
  - Positive over the trailing 12 months in Sep-25, Dec-25 and Feb-26.
  - "Adjusted" FCF positive over the trailing 12 months in Aug-26.
  - Cash was ~$2B in Feb-2023.
- **Revenue by cloud:** the only figure is "Databricks' AWS business has already surpassed a $1 billion run rate" (company, Oct-15-2024). No Azure or GCP share was found.
- **Microsoft earnings calls:** I scanned all transcripts from FY17 to FY27 Q1 on stockanalysis.com.
  - Only qualitative mentions: "rapid adoption of Azure Databricks" (Apr-2018), "Databricks ... on Azure, are growing" (Apr-2025), and "Azure Databricks and Snowflake on Azure both accelerated" (Jul-2025).
  - Microsoft has never given a number for Azure Databricks, and there is no mention in the FY26 calls or the Oct-2026 call.
  - microsoft.com IR pages blocked automated access.

## 7. Run-rate definition
- **No formula was found** (last month ×12, last quarter ×4 or anything else).
- Fortune (Mar-2023): in 2022 Databricks "adjusted its financial models to report run rate, rather than ARR".
- CFO Conte (a16z, Jul-2025): revenue recognition is "based entirely on output" (consumption), and the company uses AI to "forecast our true consumption-based ARR".
- Fortune (Dec-2024) glosses run-rate as "a metric that projects a company's future revenue". That is the journalist's wording, not the company's.

## Searched, not found
- FY21, FY22 and FY26 recognized revenue.
- Customers above $100K.
- Q1 FY26, Q1 FY27, Q2 FY25 and Q4 FY25 actual run-rates.
- Revenue share by Azure or GCP.
- A numeric Azure Databricks figure from Microsoft.
- A run-rate formula.
- Any Q3 FY27 figure or other new revenue number in Oct–Dec 2026.

Blocked or paywalled, so only the visible text was used:
- Bloomberg (2022-02-15 and 2026-12-02).
- Seeking Alpha (WSJ FY26 report).
- The Information (Nov-2025 margin story; Sep-2025 headline "Databricks Reports $4 Billion in Annualized Sales, Rising 50% Year Over Year").
- Axios.
- microsoft.com IR.

## Added 2026-12-05 (after the audit corrections)
- **Run-rate definition, 2022:** TechCrunch, Aug 12, 2022 ([link](https://techcrunch.com/2022/08/12/as-other-startups-slash-spending-and-hoard-cash-databricks-hits-accelerator/), archived at data/raw/disclosures/2026-12-05/tc_2022_0812_accelerator.txt): "Databricks now says that it's no longer counting ARR, but instead looks at quarterly earnings and calculates a yearly run rate instead." This reads as quarter x 4 in 2022. The rebuild uses latest month x 12 because it fits recognised FY revenue better. Not yet reconciled.
- **$1B timing:** the WSJ report that broke the $1B figure is paywalled and not archived. Contemporaneous TechCrunch (company spokesperson) says "in recent months" with no precise timeline, so the row is dated at the statement. Fortune (Mar 2023) later says Q2 2022.

# Databricks revenue / run-rate disclosures, 2019 to 2026-12-05: notes

Companion to `arr_disclosures_research.csv` (35 rows: 18 company, 15 press, 2 third-party). Every value in the CSV was seen on the cited page.

## Headline series (total company)

| Announced | Period | Metric | Value | YoY | Source |
|---|---|---|---|---|---|
| 2019-10-22 | Q3 CY19 | run-rate | $200M | ARR "well over 2.5x" | Company (Series F) |
| 2020-10-14 / 2021-01-13 | Q3 CY20 | run-rate | ~$350M / $350M+ | (~75% implied) | TechCrunch / Company |
| 2021-02-01 | end CY20 | ARR | $425M | 75% | TechCrunch |
| 2021-08-31 | mid-2021 | ARR | $600M | 75% | TechCrunch |
| 2022-02-17 | end CY21 | ARR | >$800M | >80% | TechCrunch |
| 2022-08-05 | ~Q2 2022 | run-rate | >$1B | ~80% | TechCrunch (WSJ first) |
| 2023-06-13 | FY23 (Jan-23) | revenue | $1B | >60% | Bloomberg |
| 2023-09-14 | Q2 FY24 (Jul-31-23) | run-rate | >$1.5B | >50% | Company (Series I) |
| 2024-03-07 / 04-17 | FY24 (Jan-24) | revenue | >$1.6B | >50% | TechCrunch / Company |
| 2024-06-12 | Jul-24 (forecast) | run-rate | $2.4B | 60% | CNBC |
| 2024-12-17 | Q4 FY25 (Jan-31-25), expected | run-rate | >$3B | >60% (Q3 FY25) | Company (Series J) |
| 2025-06-11 | FY25 (Jan-25) | revenue | $2.6B | n/a | CNBC |
| 2025-06-11 | Jul-25 (forecast) | run-rate | $3.7B | 50% | CNBC |
| 2025-09-08 | Q2 FY26 | run-rate | >$4.0B | >50% | Company (Series K) |
| 2025-12-16 | Q3 FY26 | run-rate | >$4.8B | >55% | Company (Series L) |
| 2026-02-09 | Q4 FY26 | run-rate | >$5.4B | >65% | Company |
| 2026-06-16 | intra-Q2 FY27 | annualized rev | $6.9B | >80% | CNBC (Data+AI Summit) |
| 2026-08-13 | Q2 FY27 | run-rate | >$7B | >80% | Company ($190B round) |

Segment run-rates:
- **Data warehousing** (renamed over time from Databricks SQL to Data Warehousing to Lakehouse): $100M in Apr-23, >$250M around FY24, >$400M in Jun-24, $600M in Dec-24 (>150% YoY), a $1B target for Jan-26, >$1B in Q3 FY26, and >$1.5B in Q2 FY27 (>100% YoY).
- **AI products**: >$1B (Sep-25 and Dec-25), >$1.4B (Feb-26), $1.7B (Jun-26, CNBC only).
- **Lakebase**: >$100M (Aug-26).

Other KPIs:
- **Customers above $1M run-rate**: >300 (Q2 FY24), 500+ (Dec-24), 650+, >700, >800, then >1,000 (Aug-26).
- **Customers above $10M**: ~50 (Jun-25), >70 (Feb-26), >100 (Aug-26).
- **Net retention**: >150% (CY21), then >140% from FY24 through Feb-26. It is not disclosed in Aug-26.
- **Gross margin**: subscription gross margin was 80%+ in 2020, 85% non-GAAP in Q2 FY24, and >80% in FY24, FY25 and Dec-24. In June 2026 Ghodsi declined to give a figure and said it "will go lower".
- **Free cash flow**: FCF-positive was expected for the first time in Q4 FY25. FCF was positive over the trailing 12 months as of Sep-25, Dec-25 and Feb-26. Aug-26 changes the wording to "adjusted" FCF.
- **Total customers**: 5,000+ (2021), 7,000+ (early 2022), 9,000 (2023), 10,000+ (Sep-23 to Jan-25), 15,000+ (Jun/Aug-25), 20,000+ (Jul-26).

## Conflicts and caveats
- **Period-end dates are not stated in the 2025–2026 releases.** The Sep-25, Dec-25, Feb-26 and Aug-26 releases say only "Q2/Q3/Q4". The quarter-end dates in the starting brief (e.g. "quarter ended Jul 31 2026") come from the fiscal calendar (FY ends Jan 31), not the releases, so `period_end` is left blank for those rows. Only the Series I (Jul 31 2023) and Series J (Oct 31 2024 / Jan 31 2025) releases give explicit dates.
- **Pre-2022 figures appear to use the calendar year** ("end of 2020", "end of 2021", "Q3 2019/2020"). They are not on the Jan-31 fiscal calendar.
- **2021 ARR figures are press-only.** The company's own Series G and Series H releases (fetched) contain no revenue numbers. The $425M and $600M figures are sourced to TechCrunch.
- **Forecasts vs. actuals.** $2.4B (Jun-24), $3B (Dec-24) and $3.7B (Jun-25) were all forward-looking. Reuters framed the Sep-25 $4B as "on track to hit", but the company release says it "crossed" $4B during Q2.
- **Run-rate vs. revenue.** FY revenue ($1B FY23, $1.6B FY24, $2.6B FY25) runs well below the exit run-rates. No FY26 (Jan-26) recognized-revenue figure was found.
- **Metric definitions shift.** "ARR" (2019–2022), "revenue run rate" (2022 onward) and "annualized revenue" (CNBC) are used interchangeably. None is audited. The data warehousing product label also changes (SQL to Data Warehousing to Lakehouse).
- **AI run-rate.** The $1.7B figure (Jun-26) appears only in CNBC and is not in the Aug-26 release.
- **False lead.** A ~$9.2B "Q3 2026" figure on allied.vc belongs to Palantir in a comparison table, not to Databricks. A TechStackIPO claim that Databricks filed an S-1 is contradicted by other sources and could not be verified.

## Gaps
- **No Q1 FY27 (quarter ending Apr-30-2026) figure found.** The nearest is the $6.9B from Jun-16-2026.
- **No Q3 FY27 (quarter ending Oct-31-2026) figure and no new revenue figure in Nov–Dec 2026.** Recent news covers funding talks, not revenue: WSJ (Nov-20-2026) reported talks at ~$225B, and Bloomberg (Dec-2-2026) reported talks at $232B pre-money, $2–3B, TPG leading. Coverage of both only restates the August $7B figure. The Bloomberg article itself returned 403. Nov-2026 EMEA (~$3B investment) and Canada (+125%) releases were seen only as headlines, and no company-level revenue figure was found in them.
- **No public S-1.** In Aug-2026 Ghodsi said the company intends to IPO, but not now.
- Missing data points:
  - FY26 recognized revenue.
  - Any 2026 gross margin number.
  - Customers >$10M before 2025.
  - Run-rate disclosures between Sep-23 and Jun-24, other than FY24 revenue.
  - The original Aug-2022 WSJ piece and the 2019 release subhead ("Exceeded $200M Revenue Run Rate During Q3 2019"), which was seen only in a search snippet.

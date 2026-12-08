# Deliverables plan: the deck and the dashboards

The end goal is a nine-slide deck for a 60-minute slot and an investor-facing dashboard with the forecast. An analyst-facing dashboard sits behind both as the audit trail. This plan follows Kate's draft, with the agreed changes (research/step4_closeout.md, section 2) and the 2026-12-06 sign check applied.

## Three artifacts

| Artifact | Audience | What it holds | Where |
|---|---|---|---|
| Deck | Investment committee | Nine slides, answer first, one finding and one exhibit each; appendix behind | To build after Step 5 |
| Investor dashboard | Investors, live during slide 6 | Seven pages: only what made the cut, with the forecast | New artifact, to build |
| Analyst dashboard | The team, and anyone checking a claim | Every source, test, failure and the archive | Current artifact (tabs 1–3); tab 3 opens with "What we know, how sure we are, and where it goes" |

Both dashboards read the same data files, so a number cannot differ between them.

## Core message (Kate, 2026-12-06)

If no further alternative-data signal holds up, the deck and the investor dashboard carry this framing, near verbatim (slide 1 reasons, slide 5 headline, slide 6 opening, the Forecast page):

> Momentum and disclosures tell us *how much*. The alternative data tells us *why* and *where*, and warns us if it changes. We tested [N] ways the free data could improve the number, and none held up honestly. That is itself a finding: be sceptical of anyone selling a free-data signal for this company.

[N] = 416: the 412 tests used to choose in Step 3, plus the 4 Tranco tests of Step 4c (research/step4c_probes.md). Both Step 4c ideas failed, so this framing applies.

## Timing

40 minutes of content, 15 minutes of questions, 5 minutes of buffer. Sections 5 and 7 can each take a second slide.

## The deck

### 1. The call (3 min)
- **Headline:** "Databricks' ARR growth is stable near 80%, driven by existing customers spending more." (Step 5 base case, B1; research/step5_results.md)
- **On the slide:**
  - An outlook table with bear, base and bull run-rates at Oct 31 2026 (nowcast) and Jan 31 2027 (one quarter ahead), each with YoY growth and net-new ARR. Jul 31 2027 appears only as a labelled extrapolation, shown as a span from the downside to the base with equal weight (decided 2026-12-06). Bear and bull use the widened (calibrated) ranges.
  - Three one-line reasons, each naming its evidence.
  - One confidence line: the model's out-of-sample error against the baselines.
- **Exhibit:** the forecast fan chart against the disclosed floors, not a composite index (the tested composite did worse than the baseline).
- **Source:** Step 5.

### 2. What we know, and where the gap is (3 min)
- **Headline:** "Company disclosures show growth rising from above 50% to above 80%. Nothing covers the months since July."
- **On the slide:**
  - The four dated floors, >$4.0B, >$4.8B, >$5.4B and >$7.0B, with stated growth of >50%, >55%, >65% and >80% (announced Sep 2025 to Aug 2026; periods to Jul 2025 – Jul 2026).
  - Net-new ARR by period.
  - The gap after July 31, 2026.
  - The hard October comparison.
- **Exhibit:** run-rate with disclosure markers, and net-new bars beneath.
- **Source:** tab 2b, 2c.

### 3. How Databricks makes money (4 min)
- **Headline:** "Most growth comes from existing customers running more."
- **On the slide:**
  - Consumption billing, and the growth equation.
  - Two facts:
    - Retention above 140% while growth was above 65% (January 2026).
    - $1M+ customers up about 54% while run-rate grew over 80% (year to July 2026).
  - The product lines:
    - Warehousing above $1.5B, growing over 100%.
    - AI above $1.4B (January 2026).
    - Lakebase above $100M.
  - Comps that also bill on usage.
- **Exhibit:** a growth-equation tree with the existing-customer share marked (at least 40 of 68 points, January 2026).
- **Source:** tab 3a, tab 1b, tab 2f.

### 4. From drivers to signals (4 min)
- **Headline:** "Downloads of customer tooling sit closest to paid, running workloads."
- **On the slide:**
  - The driver-to-signal map.
  - Linux downloads (97–99% of the total) stand for servers and pipelines; Windows and macOS stand for people trying the product.
  - The Free Edition caveat (June 2025).
  - The August 2026 PyPI break.
- **Exhibit:** two panels for one public comp where the truth is known: an attention signal (GitHub) against revenue, and a workload signal (client-library share) against revenue.
- **Source:** tab 3c map, signal-against-revenue panels in 3d–3f.

### 5. Which signals earned a place (7 min)
- **Headline:** "[N] of [M] candidate signals passed the registered tests, and none passed with the sign its story predicts."
- **On the slide:**
  - The tests, from tab 3c "How every signal is tested".
  - The ranking table, with the sign check.
  - The rejected signals and why.
  - Tests run: 412 used to choose, 529 in all.
- **Exhibit:** the ranking table plus one scatter of signal growth against revenue growth across comp-quarters.
- **Source:** tab 3c tests, 3d scatter, 3g scorecard and sign check, 3h archive.
- **Wording rules:**
  - "Nowcasts the current quarter" (lead 0). Desktop installs are the only year-ahead result.
  - Report counts ("4 of 5 comps"), not "every".

### 6. What the signals say now (8 min)
- **Headline:** "[Customer tooling, product mix and share versus Snowflake, in one line each]."
- **On the slide:** a live walk of the investor dashboard: Momentum, Adoption, Product mix, Competition. Three findings: expansion, product mix, share versus category.
- **Exhibit:** the dashboard, with three screenshots as backup.

### 7. The forecast (6 min)
- **Headline:** "Base case: run-rate of $9.9B at January 31, 2027, up about 80% year over year." Downside if the lead over peers fades at the comps' pace: $9.2B, up 69%.
- **On the slide:**
  - The method in three lines.
  - Out-of-sample error beside the three baselines, on comps and on Databricks, and why the base case is hold growth (the comps-selected model under-forecast Databricks at 20 of 21 origins).
  - The scenario table.
  - The three assumptions.
- **Exhibit:** fan chart and backtest table.
- **Source:** Step 5.

### 8. What would change the view (2 min)
- **Headline:** "Three indicators to watch before the next disclosure."
- **On the slide:**
  - The registered early-warning rules, or a new rule written down before its data is seen.
  - Any retention disclosure below 140%.
  - The base case's October figure, stating its basis. Floors give about $8.6B (holding 80%) and about $7.9B (recent sequential pace). The pre-registered nowcast median is $8.53B ($8.08–8.99B).
  - A weekly refresh cadence.
- **Exhibit:** the Momentum scorecard with thresholds.

### 9. Limits and next data (3 min)
- **Headline:** "The sample is small and the signals are proxies. Cloud-spend panels would tighten the estimate most."
- **On the slide:**
  - Few Databricks points.
  - Floors.
  - Downloads as proxies.
  - Relationships borrowed from comps.
  - Free Edition noise.
  - The August 2026 PyPI break.
  - The ranked paid-data table.
- **Source:** tab 3h, "If we could buy data".

### Appendix
- Ground-truth table with sources (tab 2i).
- Cleaning rules and coverage (research/step3_cleaning.md).
- Comps-panel results by company (tab 3g; research/step3_screening.md).
- Model specification (Step 5).
- Rebuild steps. The repository is private, so access is given on request.

## Investor dashboard: seven pages

Charts show YoY growth unless noted. "From" names the analyst-dashboard source.

| Page | Charts | From | Status | Slides |
|---|---|---|---|---|
| Momentum | Run-rate with disclosure markers and net-new bars; forecast fan against disclosures; scorecard (latest, three-month change, direction, threshold) | Tab 2; Step 5; tab 3f | Fan chart and three-month change to build | 1, 2, 8 |
| Adoption | Customer tooling as a share of peers; Linux versus Windows/macOS; downloads by country group | Tab 3d; pypi_country_monthly | Country chart to build | 4, 6 |
| Product mix | AI, SQL and platform package growth (indexed); each line's share; disclosed segment run-rates as markers | Tab 3d; tab 1 | Ready to move | 3, 6 |
| Competition | Connector and dbt adapter shares (Databricks, Snowflake, BigQuery); peer and hyperscaler growth | Tab 3d; tab 1 | Ready to move | 6 |
| Go-to-market | Open roles by function and region; go-to-market share of open roles | Tab 3e | Ready to move (snapshot) | 6 |
| Forecast | Fan chart with baselines; scenarios; backtest; ranking table and scatter | Step 5; tab 3g, 3d | Step 5 | 5, 7 |
| Data and methods | Sources, refresh dates, coverage, cleaning rules, limitations | Tab 2i; research notes | To consolidate | 9, appendix |

Dropped from the draft:
- **Search and certification interest:** Trends fails every test, and Credly has no counts.
- **Downloads deflated by total PyPI:** total PyPI grew about 40-fold from automation, so we use peer shares.
- **The composite signal index:** worse than the baseline.

## Build order (deadline December 8)

1. **Analyst dashboard close-out:** findings section, tests, signal-against-revenue panels, sign check, Linux split, product mix, paid-data table. Done 2026-12-06.
2. **Step 5 forecast:** momentum plus peer growth. Whether any signal enters depends on the sign-check decision.
3. **Investor dashboard:** Momentum, Forecast and Adoption first; then Product mix, Competition, Data and methods; Go-to-market last.
4. **The deck:** most exhibits are investor-dashboard screenshots.

## Open decisions

1. **Sign check: decided 2026-12-06, option (a).** npm, PyPI client and desktop installs are left out of the forecast and kept as monitors. The alternative data enters the outlook only through a scenario rule written down before the forecast runs.
2. **Linux early-warning rule.** Add one only if written down before its data is seen.
3. **Press-reported Databricks margins.** Decide whether they appear in investor-facing material.

# Step 3d: feature selection

Written 2026-12-06, extended the same day. Code: `src/models/screen_features.py` (original protocol), `src/models/screen_extended.py` (extended protocol). Outputs: `data/processed/step3/screen_*.csv`, `ext_*.csv`, `dbx_relative_target.csv`. Tests: `tests/test_step3_screen.py`, `tests/test_step3_extended.py`. Rules: `step3_candidates.md`, sections 5, 10 and 11. Each set was written before the data it governs was compared.

**Conclusion.**
- **Free developer signals add little beyond revenue momentum at a one-quarter horizon.** Across both one-quarter protocols, 11 signal families and 431 tests, two specifications pass every rule. Each passes one protocol only, and each sits close to its bar:
  - **PyPI client-library share of peers (pip, same quarter), YoY target, original protocol.** It improves the Databricks forecast in **72%** of 4,000 rebuilt-revenue draws (bar 70%), and lowers MAE from 4.2 to 3.7 pp over 8 test quarters. It does **not** beat the baseline in the comps panel test (error ratio 1.05 on YoY, 1.00 on QoQ), so the comps evidence for it is weak.
  - **npm `@databricks/sql` share of peers (same quarter), QoQ target, extended protocol.** In the comps panel test it cuts error to 0.977× the baseline (bar 0.98) and is better at 4 of 5 comps, but on only 17 forecasts. On Databricks it improves the forecast in **82%** of draws, and MAE falls from 3.3 to 2.9 pp over 7 test quarters.
- **Everything else fails**, including the four families added in the extended protocol (PyPI desktop installs, SEC filing mentions, PyPI package baskets, new GitHub repositories) and the equal-weight composite of all signals.
- **Signals that track Databricks' story do not forecast it.** Databricks' share of new GitHub repositories rose from 5% (Q2 FY24) to 22% (Q3 FY27). Its count of companies mentioning it in SEC filings rose from 9 to 78 over five years, almost level with Snowflake's 80. Its share of HN mentions also rose. These are strong dashboard exhibits of mindshare, but none of them improves a one-quarter-ahead forecast of relative revenue growth, on comps or on Databricks.
- **The target itself carries the clearest finding.** Databricks' growth premium over its public peers has widened every year: about 6–10 log points in FY22–FY23, about 25–30 in FY25, and 35 in Q2 FY27. Over the same period peers' revenue growth slowed from about 50 log points (FY22) to 20–25 (from FY24) and has stayed there. So Databricks' acceleration is company-specific, not a market tailwind.
- **One signal has year-ahead evidence: PyPI desktop installs** (section 6). On comps it cuts the error of a 4-quarter-ahead forecast of relative growth to 0.86× the baseline; the Databricks check has only one test point. It enters the step 5 scenario narrative, not the point forecast.
- **What goes to step 5.** The forecast rests on Databricks' relative-growth momentum plus peer revenue growth. The two passing signals enter at the margin, each labelled with the evidence behind it, and the forecast is also shown without them.

**Approach.**
- **Structure (approved 2026-12-06).** Databricks' growth = the peer group's revenue growth (Snowflake, MongoDB, Datadog, Elastic; exact, from EDGAR) + a relative term.
  - Signals measured as a share of peers are tested against *relative* revenue growth: a company's own YoY minus the average of the other comps.
  - Absolute signals are tested against own revenue growth, for comparison.
- **Stage 1 (comps).**
  - For each signal family, variant (denominator) and lead of 0, 1 or 2 quarters, we correlate the signal's YoY log growth with the revenue target, company by company.
  - A pair passes if at least 3 comps have 8 or more overlapping quarters and at least 75% of them show the expected positive sign.
  - Per family, the passing pair with the highest pooled within-company correlation is frozen, separately for relative and absolute variants.
- **Stage 2 (Databricks).**
  - **Target:** YoY log growth of the rebuilt quarter-end run-rate minus the peer average, for each of the 4,000 posterior draws, through Q2 FY27. Q3 FY27 is the forecast quarter and is never fitted.
  - **Rolling origin:** fit on all earlier quarters, predict the next one; the first fit uses 8 quarters.
  - **Comparison:** the baseline is last quarter's relative growth plus a constant; the candidate adds the frozen signal.
  - **Pass rule:** the candidate's mean absolute error must be lower in at least 70% of draws.
- **Diagnostic.** Stage 2 was also run on every variant and lead. This is reported for transparency and was **not** used to choose.

## 1. Stage 1: comps (105 pairs across 11 families; the 4 extended families are in section 5)

| Family | Frozen choice | Comps with expected sign | Per-company correlation | Pooled within-company r |
|---|---|---|---|---|
| PyPI client libraries, relative | Share of pip downloads among the 7 libraries, same quarter | 4 of 5 | Datadog +0.22, Snowflake +0.11, Confluent +0.10, MongoDB +0.09, Elastic −0.11 | +0.07 |
| PyPI client libraries, absolute | Share of all PyPI downloads, same quarter | 4 of 5 | Confluent +0.81, MongoDB +0.50, Snowflake +0.44, Datadog +0.20, Elastic −0.11 | +0.29 |
| Wikipedia, relative | Share of the 7 company articles, same quarter | 4 of 5 | Snowflake +0.40, Elastic +0.33, Datadog +0.29, MongoDB +0.02, Confluent −0.06 | +0.23 |
| npm, relative | Share of 7 peer packages, 2 quarters ahead | 4 of 5 | Datadog +0.36, Snowflake +0.21, … | +0.09 |
| HN mentions, relative | Share of mentions of the 7 companies, 2 quarters ahead | 4 of 5 | Snowflake +0.76, MongoDB +0.33, Datadog +0.22, Elastic +0.04, Confluent −0.31 | +0.28 |
| HN job posts, relative | Share of job posts naming the 7 companies' products, 2 quarters ahead | 4 of 5 | Datadog +0.37, MongoDB +0.19, Elastic +0.09, Snowflake +0.07, Confluent −0.17 | +0.15 |
| HN job posts, absolute | Share of all job posts, 2 quarters ahead | 5 of 5 | Confluent +0.29, Snowflake +0.23, Datadog +0.20, MongoDB +0.10, Elastic +0.08 | +0.17 |
| Google Trends | No pair passes (at most 3 of 5 comps with the expected sign) | — | — | — |
| dbt adapters | Cannot pass: only Snowflake has a public-company analogue | 1 of 1 | Snowflake +0.37 | — |

HN mentions measured in the same quarter have the expected sign at all 5 comps (Datadog +0.50, Snowflake +0.36, Elastic +0.28, Confluent +0.23, MongoDB +0.09; pooled +0.28). The 2-quarter lead was frozen because its pooled correlation is marginally higher; the same-quarter version also fails stage 2 (40% of draws).

**Reading.** Stage-1 correlations are weak. A company's share of client-library downloads moves in the expected direction with its growth relative to peers, but noisily. The absolute version tracks own revenue more closely, because downloads and revenue both ride the same cloud-spending cycle (the 2021 boom, the 2022–23 optimisation). Under the approved structure, that cycle is captured exactly by peer revenue growth, so the absolute signal mostly duplicates it (section 4).

## 2. Stage 2: Databricks

| Family | Variant, lead | Target | Test quarters | MAE baseline | MAE with signal | Draws improved | Result |
|---|---|---|---|---|---|---|---|
| **PyPI client libraries** | Peer share (pip), same quarter | Relative YoY | 8 | 4.2 pp | 3.7 pp | **72%** | **Passes** |
| PyPI client libraries | Share of all PyPI, same quarter | Own YoY | 8 | 4.7 pp | 4.3 pp | 76% | Passes; not used (section 4) |
| HN mentions | Peer share, 2 quarters ahead | Relative YoY | 13 | 5.1 pp | 4.9 pp | 53% | Fails |
| HN job posts | Peer share, 2 quarters ahead | Relative YoY | 13 | 5.1 pp | 5.3 pp | 23% | Fails |
| HN job posts | Share of all posts, 2 quarters ahead | Own YoY | 13 | 3.8 pp | 4.6 pp | 9% | Fails |
| Wikipedia | Peer share, same quarter | Relative YoY | 13 | 5.1 pp | 5.2 pp | 20% | Fails |
| npm | Peer share, 2 quarters ahead | Relative YoY | 2 | 5.8 pp | 6.6 pp | 19% | Fails: only 2 test quarters |
| SEC filing mentions | Peer share, same quarter | Relative YoY | 13 | 5.1 pp | 5.5 pp | 17% | Fails |
| GitHub new repositories | Peer share, 1 quarter ahead | Relative YoY | 13 | 5.1 pp | 5.4 pp | 9% | Fails |
| PyPI desktop installs | Peer share, same quarter | Relative YoY | 8 | 4.2 pp | 5.0 pp | 8% | Fails |
| PyPI desktop installs | Share of basket, same quarter | Own YoY | 8 | 4.7 pp | 4.8 pp | 46% | Fails |

MAE = mean absolute error of the rolling one-quarter-ahead prediction, median across draws, in percentage points (log points × 100).

**Diagnostic across every variant (not used to choose).**
- Pip-based PyPI variants improve the forecast in 67–83% of draws at a lead of 0 or 1 quarter: peers summed, SQL peers only, peer median, or reference basket.
- All-installer peer shares range from 50% to 63%, as expected given the uv distortion.
- No Hacker News, Wikipedia, Trends, npm or dbt variant reaches 70%: the best is 55%, most are below 40%.
- So the stage-2 result is robust to the stage-1 choice within PyPI, and the failures are robust too.

## 3. Scorecard: every candidate

| # | Candidate | Status | Rule failed or reason |
|---|---|---|---|
| M1 | PyPI `databricks-sql-connector` (share of peer client libraries, pip) | **Selected** | — |
| M2 | PyPI `dbt-databricks` | Dashboard | Rule 3: only one public comp (Snowflake) has a dbt adapter. Also below 70% in every stage-2 diagnostic. Databricks' share of dbt-adapter downloads rose from 15% to about 40%: strong as a product-mix exhibit, untested as a predictor |
| M3 | PyPI `databricks-sqlalchemy` | Dashboard | Rule 2: 7 quarters of history (12 required) |
| M4 | PyPI `databricks-connect` | Dashboard | Not tested: no comp analogue, and the 2023 rewrite is a structural break |
| M5 | npm `@databricks/sql`, YoY target | Dashboard (YoY); see E5 for QoQ | Original protocol: only 2 test quarters. Extended, YoY: the median-peer variant passes the panel (0.974) on only 4 forecasts and fails Databricks (23% of draws) |
| M6 | HN job posts | Dashboard | Rule 4: worse than baseline (9–23% of draws improved). Counts are small (about 20 Databricks posts a year) |
| M7 | HN mentions | Dashboard | Rule 4: 53% of draws improved (70% required), despite the strongest comps evidence of any signal. Databricks' share of Databricks + Snowflake mentions rose from 28% (2020) to 51–53% (2025–26) |
| M8 | Wikipedia pageviews | Dashboard | Rule 4: worse than baseline (20% of draws improved) |
| M9 | Stack Overflow questions | Dashboard (history only) | Rule 3: one public comp; too few recent questions to measure current quarters (section 4) |
| M10 | Google Trends | Dashboard | Rule 3: expected sign in at most 3 of 5 comps |
| E1 | PyPI desktop installs (Windows and macOS, share of peers) | Dashboard; **medium-term indicator** (passes the 4-quarter test on comps, section 6) | Extended panel: error ratio 0.980 on QoQ, just short of the 0.98 bar (0.9805); original stage 2: 8% of draws |
| E2 | SEC filing mentions (distinct companies, trailing 12 months, share of peers) | Dashboard | Strongest stage-1 evidence of any family (3 of 3 comps, pooled r +0.47), but panel ratio at best 0.985 and only 1 of 3 comps better; original stage 2: 17% |
| E3 | PyPI package baskets per company | Dashboard | Stage 1: expected sign at only 2 of 5 comps; panel ratio at best 0.991 |
| E4 | New GitHub repositories mentioning each platform | Dashboard | Panel ratio at best 0.991; original stage 2: 9% of draws. Databricks' share rose from 5% (Q2 FY24) to 22% (Q3 FY27) |
| E5 | npm `@databricks/sql`, QoQ target | **Selected (extended protocol)** | — |
| E6 | Equal-weight composite of all relative signals | Not used | Panel ratio 1.015 (YoY) and 1.052 (QoQ): worse than the baseline |
| D1–D8, C1–C2 | Jobs, geography, AI packages, contracts, YouTube, HN sentiment, valuation, marketplace, GitHub, OSS packages | Dashboard / context | Assigned in step 3a |
| — | Certificate logs, `databricks-sdk` net of MLflow | Left out | Failed feasibility checks (step 3a) |

## 4. Note: what absolute numbers show, and why we do not use them

**What they show.** Raw activity on every developer platform has moved by multiples for reasons unrelated to any one company:

| Platform | Movement | Likely cause |
|---|---|---|
| PyPI, all packages | 248B downloads (2023) → 458B (2024) → 781B (2025) → 1,361B (2026, to Nov) | Automated installs: CI pipelines, the uv installer, and probably AI coding agents that reinstall environments. An automated source cut daily totals by a third in Aug 2026 |
| npm | Every tracked package up 2–3× in 2026 | Same registry-wide automation |
| Stack Overflow | 1.36M questions (2022) → 0.90M (2023) → 0.45M (2024) → 0.14M (2025) → 0.03M (2026) | Very likely the rise of LLM chatbots and AI coding assistants. The decline accelerates from 2023, right after ChatGPT's launch (Nov 2022), and developers now ask those tools instead of posting questions |
| Wikipedia, all of English | 7.6B views a month (2023–24) → 6.4B (2026) | Likely AI answers in search results and chatbots, which reduce click-throughs |
| Google Trends | Every data-platform topic falls after Aug 2026 (BigQuery about −80%) | A Google-side change in how topics are measured, or search moving to AI answers |

**Why we do not use them.**
1. **They measure the platform, not the company.**
   - Example: as a share of all PyPI downloads, Snowflake's connector fell 51% YoY in the quarter to Oct 2026 while Snowflake's reported revenue grew 43%.
   - A Databricks model fed these numbers would forecast a collapse no one else sees.
2. **The useful part is already in the model, measured better.**
   - On comps, absolute downloads track revenue growth (pooled r +0.29) mainly because both follow the cloud-spending cycle.
   - The model takes that cycle directly from peers' reported revenue, which is exact.
3. **Shares cancel the platform effect.** A shock that hits every company on a platform leaves each company's share unchanged. That is why the selected signal is a share of peers.
4. **The absolute PyPI variant does pass stage 2, at 76% of draws against 72% for the peer share.** The two are statistically indistinguishable on 8 test quarters. The peer share is kept because it follows the approved structure and is protected against the next platform shock. The absolute variant is reported as a robustness check, and the step 5 forecast will be run with it as a sensitivity.

The decline of Stack Overflow and Wikipedia does not mean developers have stopped using these products. The places where developers leave a trace are moving into AI tools, which publish no free data.

## 5. Extended protocol (sections 10 and 11 of `step3_candidates.md`)

**Conclusion.** One more specification passes: npm share of peers, same quarter, on the QoQ target. The PyPI signal selected under the original protocol is not confirmed on comps. The four new families and the composite fail.

**Approach.**
- **QoQ target** added next to YoY: Databricks' QoQ log run-rate growth minus the peer average, and on comps own QoQ minus the other comps' average.
- **Panel forecast test on comps** (primary evidence). Pooled across five comps, with rolling origins by calendar quarter and at least 12 quarters of training. Baseline: company intercept plus last quarter's value. Pass: pooled MAE at most 0.98× the baseline's, lower error at 60% or more of the comps with test points, and at least 3 such comps.
- **Databricks confirmation:** the frozen specification must lower error in at least 50% of the 4,000 draws.
- **Composite:** the equal-weight average of each family's standardised relative signal (expanding mean and standard deviation, no look-ahead).
- **Four new families:** PyPI desktop installs, SEC filing mentions, PyPI package baskets, new GitHub repositories.

**Result.** 208 panel tests (11 families plus the composite × variants × leads 0–2 × two targets); 2 pass the panel; 1 passes Databricks too.

Best relative specification per family and target, with at least 3 comps tested:

| Family | QoQ: best ratio (comps better) | YoY: best ratio (comps better) | Panel | Databricks |
|---|---|---|---|---|
| **npm** | **0.977 (4 of 5), 17 forecasts** | 0.974 (3 of 4), 4 forecasts | QoQ and YoY pass | **QoQ: 82% of draws, MAE 3.3 → 2.9 pp. Passes.** YoY: 23%, fails |
| PyPI desktop installs | 0.980 (4 of 5) | 1.017 | Fails (ratio 0.9805 > 0.98) | — |
| SEC filing mentions | 0.985 (1 of 3) | 1.000 | Fails | — |
| Google Trends | 0.986 (2 of 5) | 0.989 | Fails | — |
| GitHub new repositories | 0.991 (3 of 5) | 1.027 | Fails | — |
| PyPI package baskets | 0.991 (3 of 5) | 1.020 | Fails | — |
| HN job posts | 0.993 (3 of 5) | 1.003 | Fails | — |
| PyPI client libraries | 0.995 (2 of 5) | 1.021 | Fails | — |
| Wikipedia | 1.000 (4 of 5) | 0.976 (2 of 5) | Fails | — |
| HN mentions | 1.003 (2 of 5) | 1.010 | Fails | — |
| Composite (equal weight) | 1.052 (1 of 5) | 1.015 (2 of 5) | Fails | — |

Ratio = pooled MAE with the signal ÷ baseline MAE; below 1 means the signal helps. The selected PyPI specification from the original protocol (pip peer share, same quarter) scores 1.046 on YoY and 0.996 on QoQ.

New families in stage 1 (original rules, for the record):
- **SEC mentions:** expected sign at 3 of 3 comps (Datadog +0.75, Snowflake +0.56, MongoDB +0.23; pooled +0.47), the strongest of any family. Elastic, BigQuery and Confluent average fewer than 10 mentioning companies and were dropped, as pre-registered. Stage 2: 17% of draws.
- **PyPI desktop installs:** 4 of 5 (pooled +0.16). Stage 2: 8%.
- **GitHub new repositories:** 4 of 5 at a one-quarter lead (pooled +0.22). Stage 2: 9%.
- **PyPI package baskets:** at most 2 of 5 with the expected sign. Fails stage 1.

**Conclusion.**
- The QoQ npm result is the best evidence any free signal produced: it passes the comps panel and helps on Databricks. It rests on few points (17 comps forecasts, 7 Databricks test quarters) because npm downloads start in 2022 for most packages, so it is labelled *provisional*.
- The original PyPI result is not supported by the comps panel. It is kept as a signal that helps on Databricks (72%) without corroboration from comps, and labelled accordingly.
- **Mindshare is not momentum.** The families with the clearest Databricks trends (SEC mentions, GitHub repositories, HN mentions) and the best stage-1 correlations do not forecast next quarter's relative growth. They describe a level of adoption that revenue already reflects.
- Combining signals does not help: the composite is worse than the baseline. Averaging weak, noisy signals adds noise faster than information.

**Notes on the extended run.**
- **Clarification made after the first run:** the panel test requires at least 3 comps with test points. Snowflake-only variants (SQL-peer and dbt shares) had passed with "1 of 1", which is not a panel. The rule is the same minimum as in the original stage 1, and can only remove passes (DECISIONS.md).
- **SEC noise kept as pre-registered:** "Snowflake" also matches unrelated uses (e.g. Snowflake, Arizona, in utility and bank filings). It was not filtered, because the term was fixed before seeing the data.
- **GitHub repositories:** creation counts for every platform rose sharply in 2025–26 (Databricks 5,926 → 37,971 a year; BigQuery 2,369 → 12,032), most likely AI-generated and AI-assisted repositories. Shares cancel the common part.

## 6. Four-quarter-ahead test (section 12 of `step3_candidates.md`)

**Conclusion.** One signal passes: PyPI desktop installs (Windows and macOS share of peer client libraries). On comps it cuts the error of the 4-quarter-ahead forecast of relative growth to 0.86× the baseline. The Databricks check technically passes, but rests on a single test point, so the evidence comes from comps. Every other family fails, including the mindshare signals with the clearest Databricks trends (GitHub repositories, SEC mentions) and the composite.

**Approach.**
- **Target:** relative YoY revenue growth four quarters after the forecast date.
- **Models:** baseline = company intercept plus current relative growth; the candidate adds the signal's current YoY growth.
- **Specifications:** one per family (the original stage-1 relative choice), with no search.
- **No look-ahead:** pooled rolling origins on five comps. Each fit uses only pairs whose target quarter had ended by the forecast date; the test file checks this for every origin.
- **Pass rules:** as in section 10; the Databricks check needs 50% of draws.
- **Clarification after the first run:** PyPI baskets have no plain share-of-peers variant, so they use the pip sum, as the PyPI client signal does. This was decided before any basket result existed.

**Result.** 10 families plus the composite; npm has too little history to form 4-quarter pairs on comps. 10 tests, 1 pass.

| Family (variant) | Comps forecasts | Error ratio | Comps better | Databricks (draws improved, test points) | Label |
|---|---|---|---|---|---|
| **PyPI desktop installs (share of peers)** | 45 | **0.858** | 3 of 5 (MongoDB 4.0 → 2.9, Snowflake 3.5 → 2.1, Confluent 4.5 → 3.5; Datadog and Elastic worse) | 73%, **1 test point** | Medium-term indicator (Databricks check not informative) |
| HN mentions (share of peers) | 45 | 0.988 | 3 of 5 | 32%, 7 | Tracked, not predictive |
| Google Trends (share of peers) | 32 | 1.004 | 2 of 5 | 17%, 7 | Tracked, not predictive |
| HN job posts (share of peers) | 45 | 1.029 | 2 of 5 | 45%, 7 | Tracked, not predictive |
| PyPI client libraries (pip peer share) | 45 | 1.075 | 2 of 5 | 97%, 1 | Tracked, not predictive |
| SEC filing mentions (share of peers) | 29 | 1.084 | 1 of 3 | 53%, 7 | Tracked, not predictive |
| Composite (equal weight) | 33 | 1.095 | 1 of 5 | 10%, 7 | Tracked, not predictive |
| Wikipedia (share of peers) | 45 | 1.105 | 1 of 5 | 79%, 7 | Tracked, not predictive |
| PyPI baskets (pip peer share) | 45 | 1.166 | 2 of 5 | 27%, 7 | Tracked, not predictive |
| GitHub new repositories (share of peers) | 45 | 1.448 | 1 of 5 | 18%, 7 | Tracked, not predictive |
| npm (share of peers) | 0 | — | — | — | Untestable: history too short |

The Databricks column is reported for every family as indicative; it counts only for a family that passes on comps.

**Conclusion.**
- **PyPI desktop installs are the one signal with evidence at the year-ahead horizon.** Desktop downloads stand for human developers rather than CI servers, so a rising desktop share plausibly leads revenue by a year: developers try a product before their employer's spend grows. It also nearly passed the one-quarter panel (0.9805). It enters the step 5 scenario narrative as a medium-term indicator, not the point forecast.
- **The caveat is real.** The pass comes from three of five comps, at a 0.86 ratio, among 10 tests. One pass in 10 is within what chance could produce. The Databricks check has one test point because Databricks' PyPI history starts in FY23.
- **GitHub repositories and SEC mentions fail clearly** (1.45 and 1.08). Their Databricks trends are real, but on comps they do not anticipate relative growth a year out. They remain descriptive exhibits.
- **The pre-registered note expected about 5 Databricks test points.** Families with long histories got 7; PyPI-based families got 1, because their Databricks history is short.

## 7. Number of tests

| Protocol | Tests |
|---|---|
| Original stage 1 (family × variant × lead) | 105 |
| Original stage 2, frozen choices | 11 |
| Original stage 2, diagnostic over all variants (not used to choose) | 105 |
| Extended panel test | 208 |
| Extended Databricks confirmation | 2 |
| Four-quarter test (comps) | 10 |
| **Total** | **441 (336 used to choose, 105 diagnostic)** |

With this many tests, two passes near the bar is about what chance alone could produce. That is a further reason to give the passing signals a marginal role, and to show the forecast without them.

## 8. Limitations

- **Few test points.** Stage 2 scores 8 quarters for the selected signal. One quarter can change the verdict: the first run scored 84% on 7 quarters; after a fix it scored 72% on 8. Read it as "more often helpful than not", not as a precise estimate.
- **Code fixes made after the first run (2026-12-06), before the result was final:**
  1. Months with zero activity were dropped everywhere. They are now dropped only before a series' first activity, because a zero job-post count is a real observation.
  2. Stage 2 took last quarter's growth from the signal's own quarter list, so any gap in the signal shortened the test. It now comes from the target series, which has no gaps.

  Neither fix changes a rule. Both changed results: HN job posts went from untestable to failing, and the PyPI signal from 84% to 72%. Both runs are recorded here.
- **The target is a rebuilt path.**
  - Each quarter's value is smoothed with disclosures made later, so both baseline and signal see a slightly cleaner target than a real-time forecaster would. Their errors are understated equally, and the comparison between them stays fair.
  - The draws carry the rebuild's uncertainty into the test.
- **Weak stage-1 evidence.** On comps, the selected signal's correlations are small (+0.07 pooled). The case for it rests mostly on stage 2. This is stated wherever the signal is used.
- **Peer set.** Snowflake, MongoDB, Datadog and Elastic are the closest public analogues with long histories, not perfect ones. BigQuery is part of Google and reports no revenue. Confluent stopped filing in 2026 and is used in stage 1 only.

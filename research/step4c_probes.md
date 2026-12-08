# Step 4c: feasibility checks for two new alternative-data ideas

Written and committed on 2026-12-06 **before** any data for either idea was looked at. The checks below decide only whether an idea has enough clean history to be tested. They do not look at revenue. If an idea passes, it goes through the same registered tests as every other signal (research/step3_candidates.md section 5, and the extended protocol), with the one-quarter scope agreed on 2026-12-06: same quarter and one quarter back.

Companies: Databricks and the five comps in the panel (Snowflake, MongoDB, Datadog, Elastic, Confluent).

Window: fiscal quarters Q1 FY22 to Q3 FY27 (Feb 2021 to Oct 2026), Databricks' fiscal calendar, 23 quarters.

## Idea 1: open roles from archived job boards

**Causal story.** Hiring, sales hiring most of all, comes before bookings. A rising share of open roles (relative to peers) means a company expects demand to grow. Expected sign: positive. Expected lead: 0 to 2 quarters (only 0 and 1 are in scope).

**Source.** The Internet Archive's Wayback Machine: the public CDX index of archived pages, and the archived pages themselves. No login. One job-board address per company, found by searching the CDX index for the company's careers pages; where a company changed job-board software, each address is used for its own period.

**Measure.** The number of open roles on the board, read from each archived copy. The quarterly value is the median over the quarter's usable copies.

**Usable copy.** An archived copy (HTTP 200) from which the full count of open roles can be read: either a stated total, or a full list of postings on one page. A copy that shows only part of the list (paged, or loaded by script after the page opens) is not usable.

**Go rule.** Go only if Databricks **and** at least 3 of the 5 comps each have:
1. at least 16 of the 23 quarters with at least one usable copy (16 levels give 12 quarters of year-over-year growth, the registered minimum history), and
2. no run of more than 2 consecutive quarters without one.

A company that fails is left out of the panel; the idea fails if fewer than 3 comps remain.

## Idea 2: Tranco website ranking

**Causal story.** Traffic to a company's website (docs, sign-ups, the console) rises with use. A rising rank relative to peers means more people are using or evaluating the product. Expected sign: positive. Expected lead: 0 to 1 quarter.

**Source.** The Tranco list (tranco-list.eu), a research ranking of the top 1 million websites, published daily since 2019 and archived with permanent list ids. No login. Domains: databricks.com, snowflake.com, mongodb.com, datadoghq.com, elastic.co, confluent.io.

**Measure.** Rank on the list for the last day of each fiscal quarter (or the nearest earlier day with a list). The signal is log rank relative to peers: minus (log rank of the company − mean log rank of the six), so a higher value means relatively more traffic.

**Known risk.** Tranco averages several underlying rankings, and the set changed over time (for example, Alexa stopped in 2022). A change in the set can move every rank at once, and not equally.

**Go rule.** Go only if both hold:
1. **Coverage.** All six domains are in the top 1 million in at least 20 of the 23 quarter-end lists.
2. **No unmanageable break.** For each change in Tranco's set of underlying rankings that falls inside the window, as documented by Tranco: the quarter-on-quarter change in the relative signal across that change is, for at least 4 of the 6 domains, within the range of the same domain's quarter-on-quarter changes in quarters with no documented change (between its minimum and maximum). If the documented changes cannot be dated, this rule is checked on the largest quarter-on-quarter move of the median log rank of the six, and that quarter is treated as the break.

## What happens next

- **Both fail:** no new signal. The deliverables use the core message in research/deliverables_plan.md, with [N] = 412.
- **One or both pass:** collect the full series, write down the transform (share of peers, YoY and QoQ log growth, leads 0 and 1) and run them through tests 5 and 6, and the sign check. [N] rises by the number of new tests and is reported.

## Results (2026-12-06, after the rules above were committed in 9804206)

### Idea 1, archived job boards: **no-go**

**Conclusion.** Archived copies exist for every company, but the open-role count can be read for only Databricks (2021–22) and Snowflake. The idea needs Databricks and at least 3 comps, so it fails before any revenue comparison.

**Approach.** Stage A listed the archived copies (HTTP 200) of 24 candidate job-board addresses with the Wayback CDX index (`src/collectors/wayback_jobs_probe.py`). Stage B downloaded one copy per company-address per year and looked for a readable count: links to individual postings, or a stated total (`src/collectors/wayback_jobs_sample.py`). Raw CDX answers and copies: `data/raw/wayback_jobs/2026-12-06/`.

**Result.**

| Company | Address with most coverage | Quarters with a copy (of 23) | Count readable? |
|---|---|---|---|
| Databricks | databricks.com/company/careers/open-positions | 23 | 2021–22 only (257 and 445 posting links); from 2023 the list loads by script after the page opens and the copy holds none |
| Snowflake | careers.snowflake.com/us/en/search-results | 22 | Yes, an embedded total (`totalHits`: 427, 1000, 430, 663, 440, 403 in the July samples); the 2022 value of 1000 looks like a display cap |
| MongoDB | mongodb.com/careers/departments | 9 (2021 to Mar 2023) | 2021–22 only (per-department totals) |
| Datadog | careers.datadoghq.com/all-jobs; the Greenhouse API | 15; 3 | No on the careers page; the API copy is readable (422 roles, Jun 2021) but archived only 3 times in the window |
| Elastic | jobs.elastic.co; elastic.co/about/careers | 20; 7 | No: loaded by script |
| Confluent | careers.confluent.io; jobs.ashbyhq.com/confluent | 15; 4 | No: loaded by script |

**Limit.** The search covered 24 likely addresses per the rule, not every possible one. A company's job-board data feed could have been archived under an address we did not try; finding it would mean open-ended searching, which the time box did not allow.

### Idea 2, Tranco website rank: **go, with a noise warning**

**Conclusion.** Tranco passes both registered rules, so it goes to the forecast tests. The series is noisy, Databricks' most of all, so expectations should be low.

**Approach.** For each of the 23 quarter ends, the Tranco list for that day, its configuration, and the six domains' ranks (`src/collectors/tranco_probe.py`; raw extracts with each full list's SHA-256 in `data/raw/tranco/2026-12-06/`; series in `data/processed/step4/tranco_ranks.csv`). Each list's configuration names the rankings it combines, which dates the changes exactly.

**Result.**
- **Coverage:** all six domains are in the top 1 million in 23 of 23 lists (rule: 20).
- **Changes inside the window:** two. Farsight was added between the Apr and Jul 2022 lists, and between the Jul and Oct 2023 lists Alexa was dropped while Chrome UX Report and Cloudflare Radar were added.
- **Break rule:** at both changes, the quarter-on-quarter move of the relative signal is within the domain's own range in other quarters for 5 of 6 domains (rule: 4). Confluent is outside at both.
- **Noise:** the median absolute quarter-on-quarter move in quarters without a change is 0.13–0.22 log points for every domain. Databricks' range in those quarters is −1.82 to +1.52: its rank went from about 9,600 (Apr 2022) to 856 (Oct 2022), 229 (Apr 2023) and 2,202 (Jul 2023). Databricks passes the break rule partly because its other moves are so large. Its 2022 climb also straddles the Farsight change.
- **What the rank measures:** Tranco averages over 30 days, and one of its inputs (Cisco Umbrella) counts DNS lookups, which include machine traffic such as customer clusters calling Databricks' domains. The rank is therefore partly a usage measure and partly a web-traffic measure, and the split is unknown.

### Idea 2, forecast tests: **fails** (Kate approved the run on 2026-12-06)

**Conclusion.** Tranco does not improve the one-quarter forecast on comps under any of the 4 specifications, so it never reaches the Databricks check. No new signal enters the forecast; the deliverables use the core message with [N] = 416 (412 + these 4).

**Approach.** `src/models/screen_tranco.py` runs the unchanged test 5 code (`src/models/screen_extended.py`) on the registered signal, using the full Tranco history (61 lists, Apr 2019 to Oct 2026) at each company's own quarter ends (Datadog and Confluent report on calendar quarters). Test 6 runs only for a test-5 pass. The sign check is the same diagnostic as for the other signals.

**Result.** Error ratio is signal ÷ baseline; the bar is 0.98 or lower and better at 60% or more of the comps.

| Target | Lead | Forecasts | Error ratio | Comps better | Sign on comps | Databricks draws with expected sign |
|---|---|---|---|---|---|---|
| YoY | 0 | 70 | 1.013 | 1 of 5 | + | 67% |
| YoY | 1 | 65 | 1.001 | 3 of 5 | + | 19% |
| QoQ | 0 | 85 | 1.023 | 2 of 5 | − | 77% |
| QoQ | 1 | 80 | 1.020 | 0 of 5 | − | 6% |

Earlier text said this would add 8 tests; the registered scope (2 targets × 2 leads) is 4 panel tests, and no Databricks confirmation was triggered.

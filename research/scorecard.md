# Phase 0.4: post-disclosure scorecard (written 2026-12-06, before the Q3 FY27 disclosure)

**Conclusion.** The next headline will most likely read "Grows >80% YoY, surpasses $8.6B" if growth holds, or
">75%, $8.3B" if the lead fades. Because Databricks rounds its headline down by up to 7%, the run-rate figure
alone separates the two cases only at $8.7B or above (favours growth holds); no plausible headline clearly
favours the downside. The sharper test is net-new ARR: the base case needs about $1.26B in the quarter, 25%
above the record. All rules below are fixed now, before the number is known.

As of 2026-12-06 no Q3 FY27 figure has been published (latest: ">$7B, >80%" for Q2 FY27, released Aug 13 2026).
Past fiscal-quarter releases came 9 to 46 days after quarter-end, so the disclosure may land just before or
after the Dec 9 presentation.

Code: src/models/scorecard.py. Outputs in data/processed/step5/: scorecard_wording_history.csv,
scorecard_scenarios.csv, scorecard_grid.csv, scorecard_growth_grid.csv.

## 1. How Databricks words its quarter (approach and result)

Approach: every company release that states a fiscal-quarter run-rate as a floor with a growth floor, against
the rebuilt median for the same quarter.

| Quarter | Released (days after) | Headline | Rebuilt median | Headline below rebuilt by | Growth floor | Rebuilt YoY |
|---|---|---|---|---|---|---|
| Q2 FY24 | Sep 14 2023 (45) | >$1.5B | $1.60B | 6.7% | >50% | 52% |
| Q2 FY26 | Sep 8 2025 (39) | >$4B | $4.05B | 1.3% | >50% | 54% |
| Q3 FY26 | Dec 16 2025 (46) | >$4.8B | $4.79B | −0.3% | >55% | 61% |
| Q4 FY26 | Feb 9 2026 (9) | >$5.4B | $5.47B | 1.4% | >65% | 68% |
| Q2 FY27 | Aug 13 2026 (13) | >$7B | $7.41B | 5.8% | >80% | 83% |

Result: the run-rate is floored to $0.1B, or to a round $0.5B or $1B; growth is floored to 5 points. The headline
has sat up to 6.7% below the rebuilt value, growth up to 6.4 points below.

## 2. Scenario to likely wording, Q3 FY27 (quarter to Oct 31 2026)

| Scenario | Run-rate | YoY | Likely wording |
|---|---|---|---|
| Bear (base, 10th percentile) | $8.04B | 67% | >65%, >$8.0B |
| Base (growth holds) | $8.66B | 81% | >80%, >$8.6B (or >$8.5B) |
| Bull (base, 90th percentile) | $9.10B | 90% | >85%, >$9.1B (or >$9B) |
| Downside (lead fades like peers) | $8.39B | 75% | >75%, >$8.3B (or >$8B) |
| Pre-registered nowcast (trend only) | $8.53B | 78% | >75%, >$8.5B |

Q4 FY27 (quarter to Jan 31 2027): base ">80%, >$9.9B"; downside ">65%, >$9.2B" (scorecard_scenarios.csv).

Note: a round ">$8B" (like ">$7B" last quarter) is possible in every scenario and would say little.

## 3. Verdict rule (fixed before the disclosure)

1. A headline ">$H" means the true run-rate lies between H and H × 1.067 (the largest past gap).
2. Evidence ratio = chance of that range under the base ÷ chance under the downside, from each case's
   widened forecast range. Above 3: favours the base. Below 1/3: favours the downside. Otherwise: does not
   separate them.
3. If the whole range sits below the base's 10th percentile: a miss; revisit the base case. If H is above the
   base's 90th percentile: a beat; revisit the upside.
4. The same rule on the growth floor is a cross-check; the two are not combined, because growth is derived
   from the run-rate.

## 4. Scorecard, Q3 FY27

| Headline | Base percentile | Downside percentile | Evidence ratio | Verdict | Minimum net-new vs Jul 2026 |
|---|---|---|---|---|---|
| >$7.5B | 1 | 0 | 0.9 | Miss: revisit the base case | $0.09B |
| >$8.0B | 9 | 9 | 0.5 | Does not separate | $0.59B |
| >$8.3B | 21 | 37 | 0.9 | Does not separate | $0.89B |
| >$8.5B | 36 | 66 | 1.6 | Does not separate | $1.09B |
| >$8.6B | 45 | 79 | 2.3 | Does not separate | $1.19B |
| >$8.7B | 55 | 89 | 3.9 | Favours growth holds | $1.29B |
| >$9.0B | 83 | 99 | 26 | Favours growth holds | $1.59B |
| >$9.2B | 94 | 100 | 127 | Beat: revisit the upside | $1.79B |

Every $0.1B step from $7.5B to $9.5B is in scorecard_grid.csv. Growth floor: >85% favours growth holds; >60%
or lower is a miss; >65% to >80% does not separate (scorecard_growth_grid.csv).

Result: the scorecard is asymmetric. A strong headline ($8.7B or more, or growth >85%) would confirm the base
case. A weak one cannot confirm the downside, because a rounded-down floor is consistent with both. Net-new
ARR is the clearer read: the base needs about $1.26B, and the record is $1.00B (Q2 FY27).

## 5. What to do on the day (checklist)

1. Add the release as a row in data/ground_truth/arr_disclosures.csv (Kate checks it).
2. Read the verdict for the headline and growth floor from the two grids.
3. Compare with the pre-registered nowcast (data/processed/step2/nowcast_preregistered.json): inside its 80%
   range or not.
4. Refit the rebuild with the new row (`uv run python -m src.models.rebuild_databricks`), then rerun the
   forecast and this scorecard for Q4 FY27.
5. Record the outcome and any change to the base case in DECISIONS.md.

## Update after the base case moved to C2 (2026-12-06)

The verdict rule is unchanged; it now compares the base (C2) with the downside (M1), and the grid also gives
each headline's percentile under growth holds (B1) and the ratio for growth holds vs the base.

| Scenario, Q3 FY27 | Run-rate | YoY | Likely wording |
|---|---|---|---|
| Bear (base, 10th percentile) | $7.84B | 64% | >60%, >$7.8B |
| **Base (C2)** | **$8.44B** | **76%** | **>75%, >$8.4B (or >$8B)** |
| Growth holds (B1, former base) | $8.66B | 81% | >80%, >$8.6B (or >$8.5B) |
| Bull (base, 90th percentile) | $8.93B | 87% | >85%, >$8.9B (or >$8.5B) |
| Downside (M1) | $8.39B | 75% | >75%, >$8.3B (or >$8B) |

Verdicts: >$7.3B or lower is a miss; $7.4B–$8.7B does not separate base and downside (their October medians
are only $45M apart; they diverge in January); $8.8B–$8.9B favours the base; $9.0B or more is a beat. No
headline favours growth holds over the base by 3x or more (largest ratio 2.6), so the January quarter is the
first that can tell them apart. Growth floor: >85% favours the base, >90% is a beat, >55% a miss.

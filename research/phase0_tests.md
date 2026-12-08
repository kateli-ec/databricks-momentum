# Phase 0.3: effective sample and formal model comparison

Registered 2026-12-06, before running. Results are added below the line after the run.

## Question

The Step 5 backtest has 80 comps cases one quarter ahead and 75 two quarters ahead, and 21 / 20 Databricks
origins. These are not independent: cases at the same date share the market, and two-quarter forecasts from
consecutive origins share a quarter of outcome. How many independent observations do we really have, and
are the differences between models larger than chance?

## Data (unchanged from Step 5)

- Comps: data/processed/step5/backtest_cases.csv, h = 1 and 2, models B1, B2, B3, M1.
- Databricks: the per-draw backtest cases built by `forecast_diagnostics.dbx_cases` (4,000 draws of the
  rebuilt path).

## Loss and comparisons

- Loss: absolute error of YoY log growth, in percentage points (the Step 5 selection metric).
  Squared error is reported as a secondary check.
- Loss differential d = |e_B1| − |e_other|; positive d means the other model was more accurate than B1.
- Comparisons: B1 vs M1 (primary), B1 vs B2, B1 vs B3.

## Tests

1. **Comps, cross-section handled by date.** Average d across companies within each calendar quarter of
   origin, giving one series per horizon. Diebold–Mariano statistic on that series with a Newey–West (HAC)
   variance, lag h − 1, Harvey–Leybourne–Newbold small-sample correction, two-sided p-value from
   Student t with n − 1 degrees of freedom.
2. **Non-overlapping origins.** For h = 2, split the date series into two subsamples of alternating
   origins (no shared target quarters) and run a plain t-test on each. For h = 1 origins already do not
   overlap.
3. **Databricks.** The same Diebold–Mariano test on the series of d across origins, computed on every
   draw of the rebuilt path. Report the median-draw statistic and the share of draws with p < 0.05.
   For h = 2 also the two non-overlapping subsamples.

## Effective sample

- Comps, within-date correlation: design effect 1 + (m − 1)ρ, with m the mean number of companies per
  date and ρ the intraclass correlation of d (one-way ANOVA estimator, floored at 0).
- Serial correlation: n_eff = n / (1 + 2 Σ_{k=1}^{L} (1 − k/(L+1)) ρ_k), Bartlett weights, L = h − 1
  (the overlap the design creates), with ρ_k floored at 0 so n_eff ≤ n.
- Power: the smallest mean |d| that a two-sided 5% test would detect with 80% power at that n_eff,
  MDE = (1.96 + 0.84) × sd(d) / √n_eff, and the n_eff needed to detect the observed mean.

## How the result will be used

- If B1 vs M1 is not significant on comps and the observed gap is below the MDE, the comps backtest
  cannot separate the models and the base-case choice rests on the Databricks evidence and the step 3
  reference class (about 40 companies), which is then required, not optional.
- If B1 is significantly better than M1 on Databricks (p < 0.05 on most draws), the deviation from the
  registered rule (DECISIONS.md, 2026-12-06) is supported by a formal test, not only by the error table.
- Nothing here changes the forecast.

---

## Results (run 2026-12-06, src/models/phase0_tests.py)

Outputs: data/processed/step5/dm_tests.csv, data/processed/step5/effective_sample.csv. Loss differential d is
|e_B1| − |e_other| in percentage points of YoY growth; negative means B1 was more accurate.

### Effective sample (B1 vs M1, absolute loss)

| Sample | Horizon | Cases | Independent dates (n_eff) | Within-date correlation | Observed mean d | Smallest detectable d (80% power) | Dates needed to detect observed d |
|---|---|---|---|---|---|---|---|
| Comps | 1 quarter | 80 | 17 | 0.14 (design effect 1.5) | +0.24 pp | 1.0 pp | about 300 |
| Comps | 2 quarters | 75 | 10 (16 dates, overlap) | 0.38 (design effect 2.4) | +0.51 pp | 2.6 pp | about 240 |
| Databricks | 1 quarter | 21 | 21 | n/a | −2.0 pp | 2.8 pp | about 40 |
| Databricks | 2 quarters | 20 | 14 (overlap) | n/a | −4.1 pp | 4.8 pp | about 19 |

### Diebold–Mariano, B1 vs M1

| Sample | Horizon | Test | Mean d | p (absolute loss) | p (squared loss) | Draws with p < 0.05 (absolute) |
|---|---|---|---|---|---|---|
| Comps | 1 | all dates, HAC | +0.24 | 0.51 | 0.38 | n/a |
| Comps | 2 | all dates, HAC | +0.51 | 0.61 | 0.30 | n/a |
| Comps | 2 | non-overlapping halves | +0.80 / +0.22 | 0.49 / 0.82 | 0.32 / 0.41 | n/a |
| Databricks | 1 | all origins, HAC | −2.0 | 0.055 | 0.047 | 52% |
| Databricks | 2 | all origins, HAC | −4.1 | 0.037 | 0.009 | 74% |
| Databricks | 2 | non-overlapping halves | −4.0 / −4.1 | 0.037 / 0.15 | 0.002 / 0.09 | 46% / 25% |

B1 against B2 and B3: no difference on either sample (all p ≥ 0.125 with HAC; one non-overlapping comps half
at p = 0.049 for B3 two quarters ahead, in B1's favour, one of 16 such tests).

### Conclusions

1. **The comps backtest cannot tell B1 and M1 apart.** Its 155 cases are worth about 17 and 10 independent
   dates. M1's edge (0.2–0.5 pp) is a fifth of the smallest gap these data could detect, and would need
   roughly 240–300 independent dates. The registered rule's pick of M1 was therefore a coin toss in
   statistical terms, not evidence that M1 is better.
2. **On Databricks, B1 beats M1 by a margin near or past conventional significance**: p = 0.055 one quarter
   ahead and 0.037 two quarters ahead on the median draw, stronger under squared loss (0.047, 0.009), and
   the sign is the same in both non-overlapping halves. Across reconstruction draws the evidence is
   moderate (52% and 74% of draws significant). Caveat: B1 was chosen after seeing these errors, so this is
   a consistency check on the logged deviation, not an independent confirmation.
3. **The three naive baselines are indistinguishable** on both samples.
4. Per the registered use: the step 3 reference class (about 40 companies) is now required to settle
   the base case, since the five-company comps cannot. Nothing here changes the forecast.

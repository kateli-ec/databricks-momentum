# Step 3 of the rebuild plan: direction contest (registered before any data is pulled)

Registered 2026-12-06. Results go below the line at the end. Any change after this commit is logged in
DECISIONS.md with its reason.

## Question

Is Databricks' growth more likely to hold, fade like peers, or something in between over the next two
quarters? Phase 0.3 showed that the five-company comps (about 17 independent dates) cannot answer this. This
contest scores a wider set of models on a larger, longer reference class and on Databricks, under rules fixed
here.

## 1. Reference class (rule-based, outcome-blind)

1. **Screen.** SEC XBRL frames API, calendar quarters CY2010Q1 to CY2026Q2, revenue tags Revenues,
   RevenueFromContractWithCustomerExcludingAssessedTax and SalesRevenueNet (first available per company and
   quarter). A company passes if in at least one quarter its revenue was ≥ $250M (run-rate ≥ $1B) and up
   ≥ 30% on the same quarter a year earlier.
2. **Industry.** SEC SIC code 7370–7379 (computer programming, software, data processing), from the SEC
   submissions API.
3. **Business model.** Kept: software or cloud infrastructure sold mainly to businesses (subscription or
   consumption). Dropped: consumer, advertising, marketplaces, payments, IT services/outsourcing, hardware
   and resellers. Tagged from the company's name and SIC description only, before any growth path is looked
   at; each drop has a one-line reason in the output. The five Step 5 comps are included if they pass.
4. **Panel.** Full quarterly revenue history from SEC companyfacts (same parser as src/collectors/edgar.py,
   Q4 derived from the annual figure). Raw snapshots go to data/raw/edgar_refclass/<date>/.
5. **Sensitivity.** All SIC 7370–7379 passers, without the business-model filter.

## 2. Cases

- Origin: any company-quarter with run-rate ≥ $1B and YoY ≥ 30% (Databricks-like: large and fast), and at
  least 8 prior quarters of data. Horizons 1 and 2 quarters. Target: YoY log revenue growth.
- Sensitivity subset: YoY ≥ 50% at origin.
- Past only: every model is fitted on data whose target date is on or before the origin.

## 3. Models

| Code | Model | Note |
|---|---|---|
| B1 | Hold YoY growth | current base case |
| B2 | Hold last quarter's net-new revenue | |
| B3 | Hold sequential growth | |
| NN | Net-new grows at its trailing-year pace: next quarter's net-new = net-new a year earlier × (trailing-4-quarter net-new ÷ the same a year before) | net-new model, seasonal |
| M1 | Momentum + peers: peer growth next quarter + a + b × (own YoY − peer YoY) | peer growth = leave-one-out median YoY of the reference class at that date; a, b fitted on past cases |
| FADE | Hierarchical fade: future YoY = α + β × current YoY + γ × log(run-rate), fitted on past cases, with a company intercept shrunk toward zero by empirical Bayes (weight n / (n + σ²_e / σ²_u)) | for Databricks the intercept uses its own past backtest residuals only |
| C1 | Equal-weight average of B1, M1 and FADE | combination |
| C2 | Median of all six single models | combination |
| SW | M1 on Databricks with peer growth = 0.5 × Snowflake YoY + 0.5 × the Step 5 peer mean | Databricks only; a diagnostic, not eligible to win |

## 4. Scoring and decision rule

- Loss: absolute error in YoY log growth, percentage points. Diebold–Mariano against B1 with errors averaged
  across companies within each calendar quarter, Newey–West lag h − 1 and the HLN correction (as Phase 0.3).
- Scored on the reference class (primary) and on the rebuilt Databricks quarters (21 / 20 origins, 4,000 draws).
- **The base case changes from B1 only if** one model beats B1 on the reference class with p < 0.05 at both
  horizons **and** its Databricks error is no more than 1 point worse than B1's at both horizons. If several
  qualify, the lowest reference-class error averaged over the two horizons wins. Otherwise B1 stays.
- The downside case stays M1 unless FADE or C1 is significantly better than M1 on the reference class
  (p < 0.05 at both horizons), in which case it replaces M1 as the named downside.

## 5. Thesis scenarios with net-new levels (1.7)

After the contest, three scenarios for Q3 and Q4 FY27 set in net-new terms:

- **Growth holds:** net-new run-rate about the base case's level (≈ $1.26B a quarter, a new record).
- **Net-new holds at the record:** about $1.0B a quarter (the Q2 FY27 level).
- **Fade:** net-new falls back toward the trailing-year average.

Probabilities come from reference-class base rates, computed with the same origin rule: among origins with
YoY ≥ 50% and a record net-new quarter, the share where the next quarter's net-new was (a) ≥ 1.25 × the record,
(b) between the trailing-year average and 1.25 × the record, (c) below the trailing-year average. Each scenario
gets the triggers that would confirm it: the post-disclosure scorecard (research/scorecard.md) and the
alternative-data signposts.

## 6. What does not change

The Step 5 forecast and its widened ranges are not rerun unless the decision rule in section 4 fires.

---

## Results (run 2026-12-06, src/models/direction_contest.py)

### Reference class

- Screen: 121 companies in SIC 7370–7379 passed size and growth; 57 kept as business software or cloud
  infrastructure, 64 dropped with reasons (data/processed/refclass/members.csv).
- 36 of the 57 have at least one scoreable case (run-rate ≥ $1B, YoY ≥ 30%, 8 prior quarters, enough past
  training data): 173 one-quarter cases over 42 calendar quarters (2012–2026), against 80 cases over 17 in
  the Step 5 comps. Elastic and Confluent did not pass the screen (never ≥ $250M a quarter while up 30%).
- Data fix, logged: five Oracle fiscal Q4 figures were annual totals filed under quarterly periods (about 4x
  their neighbours). A guard drops any quarter at least 3x both neighbours; it removed only these five
  (dropped_spikes.csv). Real one-off quarters (BlackBerry's patent sale, Pegasystems' license timing) stay.
  Acquisition-driven jumps stay, per the registered rule.

### Errors (mean absolute error, points of YoY growth)

| Model | Ref. class 1q | Ref. class 2q | Databricks 1q | Databricks 2q |
|---|---|---|---|---|
| B1 hold growth | 8.6 | 14.5 | 3.9 | 5.3 |
| B2 hold net-new | 8.6 | 14.5 | 3.8 | 6.3 |
| B3 hold sequential | 9.5 | 16.6 | 4.1 | 6.6 |
| NN net-new trend | 16.0 | 26.8 | 4.4 | 6.3 |
| M1 momentum + peers | 9.3 | 12.9 | 7.3 | 13.3 |
| FADE hierarchical | 8.9 | 13.4 | 4.6 | 7.9 |
| C1 avg of B1, M1, FADE | 8.5 | 12.9 | 4.8 | 7.7 |
| **C2 median of six** | **7.4** | **10.9** | **3.9** | **5.8** |
| SW Snowflake-weighted (diagnostic) | – | – | 5.7 | 8.4 |

### Tests against B1 (Diebold–Mariano, date-averaged, HAC)

| Sample | C2 gain 1q | p | C2 gain 2q | p |
|---|---|---|---|---|
| Reference class | 1.1 pts | 0.002 | 3.4 pts | < 0.001 |
| Sensitivity: YoY ≥ 50% at origin | 1.4 | 0.028 | 7.5 | 0.002 |
| Sensitivity: all SIC 7370–7379 | 1.9 | 0.006 | 5.0 | < 0.001 |
| Databricks (4,000 draws) | 0.1 | 0.87 | −0.5 | 0.61 |

No other model beats B1 on the reference class at both horizons. C1 beats M1 one quarter ahead (p = 0.003)
but not two (p = 0.34), so the downside stays M1.

### Decision rule outcome

**The rule fires: C2 replaces B1 as the base case.** It beats B1 on the reference class at both horizons
(p = 0.002, < 0.001), the result holds in both sensitivities, and on Databricks it is within the 1-point
allowance (3.9 vs 3.9 one quarter ahead; 5.8 vs 5.3 two quarters ahead). The downside stays M1.

C2 from the Jul 2026 origin (point forecasts, median draw, before widening):

| Quarter | B1 (current base) | C2 (new base) | M1 (Step 5 downside) | Pre-registered nowcast |
|---|---|---|---|---|
| Oct 31 2026 | $8.75B, +83% | **$8.53B, +78%** | $8.31B, +73% | $8.53B, +78% |
| Jan 31 2027 | $10.00B, +83% | **$9.63B, +76%** | $9.11B, +66% | $9.85B, +80% |

Why the median wins: each single model fails in its own way (B1 misses turns, M1 and FADE pull fast growers
down too hard, NN over-reacts), and the median discards the most extreme forecast each time. On Databricks it
is as accurate as B1 one quarter ahead, with a small lean low (bias +1.6 / +3.6 pts).

### Net-new scenarios (registered base rates)

Origins with YoY ≥ 50%, run-rate ≥ $1B and a record net-new quarter: 28 in 20 reference-class companies.
Databricks check: the same rule on its own rebuilt history, 16 origins to Jul 2026.

| Next quarter's net-new | Reference class | Databricks' own history | Oct 2026 run-rate this implies |
|---|---|---|---|
| (a) Growth holds: ≥ 1.25x the record (≥ $1.25B) | 21% | 19% | ≥ $8.66B |
| (b) Near the record: trailing-year average ($0.84B) to 1.25x record | 25% | 69% | $8.24B – $8.66B |
| (c) Fade: below the trailing-year average | 54% | 12% | < $8.24B |

The two disagree on (b) vs (c). The reference-class fades are concentrated after calendar Q2 and Q4
records (seasonal dips at fiscal year-ends); Databricks has fallen below its trailing-year average after a
record only twice in 16 times. Both agree that the old base case (net-new ≥ 1.25x the record) happens about
one time in five; C2's October ($1.13B net-new) sits in (b).

Triggers: the post-disclosure scorecard (research/scorecard.md) maps a headline of $8.7B or more to (a);
$8.3–8.6B to (b); below about $8.2B, or growth >65% or lower, to (c).

## Adoption (Kate confirmed 2026-12-06)

C2 is the base case in src/models/forecast.py (FINAL_BASE = "C2"); B1's forecast is kept as forecast_b1.csv
and the downside stays M1 (forecast_registered.csv).

**Ranges.** C2's ranges use the same uncertainty as the Step 5 base: B1's out-of-sample residuals on the five
comps, stretched by the registered calibration factors, centred on C2's point forecast. Reason: C2's
reference-class residuals are skewed by acquisition anniversaries (when bought revenue laps, YoY drops by 10–40
points), which the rebuilt Databricks path does not have; with them the October 80% range would be $7.16B to
$9.18B. That version is kept as a stress case (forecast_c2_refclass_ranges.csv). On Databricks, C2's own
backtest errors are narrower than B1's (10th–90th percentile spread 6.8 vs 9.3 points one quarter ahead), so
borrowing B1's comps spread is not optimistic.

| Quarter | Base: C2 (bear / base / bull) | Growth holds: B1 (former base) | Downside: M1 |
|---|---|---|---|
| Oct 31 2026 | $7.84B / **$8.44B** / $8.93B; +64% / **+76%** / +87% | $8.66B, +81% | $8.39B, +75% |
| Jan 31 2027 | $8.28B / **$9.50B** / $10.25B; +51% / **+73%** / +87% | $9.93B, +81% | $9.23B, +69% |
| Jul 31 2027 (extrapolation) | **$12.0B**, +62% | $13.4B, +81% | $11.5B, +56% |

- Net-new in the October quarter: about $1.04B at the median, just above the record ($1.00B, Q2 FY27), instead
  of the $1.26B (+25%) that B1 needed.
- The medians sit about 1% below C2's point forecasts ($8.53B, $9.63B) because B1's comps residuals have a
  slightly negative median; the same effect moved B1's base from $8.75B to $8.66B.
- Jul 2027 is shown as a span from the downside ($11.5B) to growth holds ($13.4B), with the base at $12.0B.

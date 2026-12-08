# Step 5 plan: the forecast

Written and committed on 2026-12-06 **before** any Step 5 model was fitted or backtested. Changes after this point are logged in DECISIONS.md with their reason.

## 1. What we forecast

- **Quantity:** Databricks' run-rate at fiscal quarter ends, with its YoY growth and net-new ARR.
- **Horizons:**
  - Oct 31 2026 (Q3 FY27): a nowcast. The quarter has ended and the peers have reported it.
  - Jan 31 2027 (Q4 FY27): one quarter ahead.
  - Jul 31 2027: shown only as a labelled extrapolation, same model, no separate validation (Kate, 2026-12-06).
- **Jump-off:** the rebuilt path (data/processed/step2/databricks_draws.npz, 4,000 draws). Its last anchored quarter is Jul 31 2026 (Q2 FY27). Every forecast is run on every draw, so the rebuild's uncertainty carries through.
- **Modelled in growth, never levels** (CLAUDE.md). The forecast is YoY log growth. The level is the year-ago rebuilt level times exp(growth), on the same draw.

## 2. Inputs

- Databricks' rebuilt run-rate (above).
- Peer revenue growth: Snowflake, MongoDB, Datadog and Elastic, the fixed peer set of Steps 3 and 4 (PEERS_FOR_DBX), from SEC filings (comps_revenue_quarterly.csv). All four have reported the quarter ending nearest Oct 31 2026.
- **No alternative-data signal.** This is decision (a) of 2026-12-06: 416 tests found none that holds up with its expected sign.

## 3. Models

All are scored on YoY log growth. "Relative growth" is Databricks' (or a comp's) growth minus the mean growth of the peers.

| Name | Rule | Why it is here |
|---|---|---|
| **B1 Naive YoY** | YoY growth stays at the last observed value | "Holding 80%"; the simplest call |
| **B2 Naive net-new** | Net-new ARR per quarter stays at the last quarter's | The primary momentum measure (CLAUDE.md); "the recent sequential pace" |
| **B3 Naive sequential growth** | QoQ log growth stays at the last quarter's | Constant compounding; closest to the trend-only reconstruction behind the pre-registered nowcast |
| **M1 Momentum + peers** | Relative YoY growth at t+h = a_h + b_h × relative growth at t, pooled across comps without company intercepts; own growth = peer growth + relative growth | The Step 3 baseline that no signal beat, plus the category's current growth. Pooled because a Databricks-only intercept would rest on a handful of estimated quarters |

**Peer growth in M1, matching what is known on the forecast date.**
- Oct 2026 (h = 1): the peers' actual growth for that quarter, which they have reported.
- Jan 2027 (h = 2): the peers' growth is unknown, so it is held at the Oct 2026 value.
- Jul 2027: held at the Oct 2026 value as well.

The backtest uses the same information rule: the target quarter's peer growth is known at h = 1 and held at the last known value beyond that.

## 4. Backtest and selection rule

- **Where:** a rolling-origin backtest on the five comps (Snowflake, MongoDB, Datadog, Elastic, Confluent), whose revenue is exact. Minimum 36 months of training. M1's coefficients are re-estimated at each origin on data before it. Horizons h = 1 and h = 2.
- **Check on Databricks:** the same backtest on the rebuilt Databricks quarters, per draw, reported as the median across draws. Few points, so it is a check, not the deciding test.
- **Error measure:** mean absolute error of YoY growth, in percentage points.
- **Selection rule:** M1 is the base model if its pooled comps error is lower than each of B1, B2 and B3 at both h = 1 and h = 2. Otherwise the baseline with the lowest pooled comps error at each horizon is used, and the deliverables say so.

## 5. Uncertainty and scenarios

- **Fan:** for each of the 4,000 draws, the chosen model's forecast plus one residual drawn from that model's out-of-sample comps residuals at the same horizon. Reported at p10, p25, p50, p75 and p90 for run-rate, YoY growth and net-new ARR.
- **Scenarios:** bear = p10, base = p50, bull = p90 of that distribution.
- **Where the alternative data enters (decision a).** It does not change the numbers, because no weight for it has been validated. It names the signposts for which scenario is unfolding, each with a threshold set here:

| Signpost | Points to bull if | Points to bear if |
|---|---|---|
| Databricks' share of customer tooling downloads versus peers (PyPI client share, YoY) | Rising | Falling for two consecutive quarters |
| AI packages' share of Databricks downloads | Rising | Falling for two consecutive quarters |
| Registered early-warning rules (tab 3f) | No rule at Watch | Two or more at Watch for two consecutive quarters |
| Next disclosed net revenue retention | 140% or above | Below 140% |

  The current reading of each signpost is reported next to the scenario table. Readings affected by the August 2026 PyPI break are marked.

## 6. Outputs

- data/processed/step5/backtest.csv: errors per model, horizon and comp.
- data/processed/step5/forecast.csv: quantiles per horizon.
- data/processed/step5/scenarios.csv: the scenario table.
- data/processed/step5/signposts.csv: the current readings.
- data/processed/step5/summary.json.
- Tests: no look-ahead (each origin uses only data before it) and coverage checks, added to `uv run pytest`.

## 7. Grading

The Oct 2026 numbers from this model and the pre-registered trend-only nowcast (data/processed/step2/nowcast_preregistered.json, median $8.53B) are both compared with Databricks' next disclosure. Neither is edited after it.

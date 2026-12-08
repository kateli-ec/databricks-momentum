# Databricks: revenue momentum and outlook

**Verdict: decelerating gently.** Databricks' run-rate growth slows from 83% in July 2026 to about 73% by January
2027, with run-rate near **$9.50B** at January 31 2027 (80% range $8.28–10.25B) and **$8.44B** at October 31 2026.
The base case needs about $1.0B of run-rate added per quarter, at or just above the July record, so the slowdown is
mostly a base effect. Free alternative data explains where the growth comes from but does not improve the forecast,
so it is used to monitor the call with thresholds fixed in advance.

## Start here

| | |
| --- | --- |
| **Website** | https://kateli-ec.github.io/databricks-momentum/ |
| Investor dashboard | The call, the growth drivers, what to watch, data and method (four tabs) |
| Methods dashboard | The run-rate rebuild, every signal test and the model contest, for a technical reader |
| PDFs | Print versions of both dashboards, linked from the website (`docs/pdf/`) |
| This repository | Code, data snapshots, tests and the decision log (`DECISIONS.md`) |

The website is a static build of the two dashboards (`docs/`), generated from the sources in `site/` and the
dataset files they read.

### What this public copy leaves out

- **The revenue chart supplied with the case**, which is confidential: its data file, the reconciliation tables
  built from it, the sensitivity refit that used it and Methods section 2g. It was never a model input, only a
  check. The code paths that used it skip when the file is absent.
- **Full text of third-party press articles** (CNBC, Bloomberg, TechCrunch, Sacra). Each figure taken from them
  keeps its source URL and quote in `data/ground_truth/arr_disclosures.csv`. Databricks' own press releases stay.
- **Archived dashboard versions** and the commit history; this repository is a single snapshot of the final work.

## Rebuild

```bash
uv sync                                   # install
uv run pytest                             # data and no-look-ahead checks
uv run python -m src.pipeline             # rebuild every processed output and dataset (no network)
uv run python -m src.pipeline --list      # the steps, in order
```

- The default run reuses the committed run-rate reconstruction (`data/processed/step2/databricks_draws.npz`, a
  seeded PyMC fit). `--with-rebuild` refits it first; that adds three MCMC fits and takes much longer.
- `--fetch` re-collects every public source first. It needs network access and a `.env` file with the keys in
  `.env.example`. It changes the data, so it is never part of the default run.
- The pre-registered nowcast (`data/processed/step2/nowcast_preregistered.json`) refuses to be overwritten.
- `site/deck/preview.js` renders the deck locally with headless Chrome and flags overflow (set `PUPPETEER` and
  `CHROME` if they are not on the default paths).

## How the work is organised

| Folder | Contents |
| --- | --- |
| `src/collectors/` | One collector per public source. Each saves a raw snapshot with its source URL and retrieval time |
| `src/features/` | Quarterly features aligned to Databricks' fiscal quarters (ending Jan, Apr, Jul, Oct) |
| `src/models/` | Run-rate rebuild, signal screens, forecast models, the contest, scorecard, monitors |
| `src/site/` | Exports of the dataset files the dashboards and deck read |
| `src/pipeline.py` | The one-command rebuild |
| `data/raw/` | Raw snapshots, never edited |
| `data/ground_truth/` | Hand-checked company disclosures |
| `data/processed/` | Outputs by step: `step2` rebuild, `step3`–`step4` signals, `refclass` contest, `step5` forecast and monitors |
| `site/` | Dashboard sources and their dataset files (`site/deck/`: an earlier slide deck, since dropped) |
| `docs/` | The website: static builds of both dashboards and the PDFs |
| `research/` | Plans written before each test, results and the rebuild log |
| `tests/` | Row counts, date coverage, duplicates, sources present, no look-ahead |

Every modelling choice and its reason is in `DECISIONS.md`. `research/rebuild_log.md` records each step of the
final plan: approach, result, conclusion and whether the next step changed.

## Data rules

- Free, public sources only; no paid APIs and no logged-in scraping.
- No generated, mocked or hard-coded data. If a source fails, the collector stops and reports it.
- Every series is aligned to Databricks' fiscal quarter-ends. Models forecast growth rates, never levels, and are
  scored out of sample against simple baselines. A signal dated after a quarter-end never predicts that quarter.
- PyPI history comes from the public ClickHouse mirror; GitHub data from the GitHub API.

## Data dictionary (main files)

| File | One row per | Key columns |
| --- | --- | --- |
| `data/ground_truth/arr_disclosures.csv` | Company or press statement about run-rate, segments or customers | `announce_date`, `period_end`, `metric`, `value_usd_m`, `is_floor` (stated as "surpasses"), `stated_yoy_pct`, `source_url`, `quote` |
| `data/processed/comps_revenue_quarterly.csv` | Peer company and fiscal quarter (SEC XBRL) | `ticker`, `end`, `revenue`, `run_rate_usd_m` (quarter × 4), `yoy_pct`, `source_url` |
| `data/processed/step2/databricks_quarterly.csv` | Databricks fiscal quarter, rebuilt | `rr_p10/p50/p90` (run-rate, $M), `net_new_*`, `yoy_pct_*`, `level_disclosed_near`; rows after Jul 2026 are the trend extrapolation |
| `data/processed/step2/databricks_draws.npz` | 4,000 posterior draws of the monthly run-rate path | Input to every forecast and signal test |
| `data/processed/step3/features_quarterly_dbx.csv` | Signal family, entity, variant and fiscal quarter | `value`, `yoy_log`, `qoq_log` (log growth) |
| `data/processed/step4/signal_ranking.csv` | Tested signal family | `rank`, `comps_panel_best_ratio` (error with ÷ without the signal), `dbx_1q_share_improved_pct`, `sign_check`, `tier_label` |
| `data/processed/refclass/contest_scores.csv` | Model, sample and horizon in the contest | `cases`, `dates`, `mae_pp` (log points of YoY growth), `bias_pp` |
| `data/processed/step5/forecast.csv` | Forecast quarter (base case C2) | `rr_p10`–`rr_p90`, `yoy_pct_*`, `net_new_*`, each model's point forecast |
| `data/processed/step5/scenarios.csv` | Quarter and scenario (10th-percentile edge, downside, base, growth holds, 90th-percentile edge) | `run_rate`, `yoy_pct`, `net_new`, `description` |
| `data/processed/step5/monitors.csv` | Item to watch | `reading`, `as_of`, `bull_if`, `bear_if` (fixed Dec 6 2026), `lean`, `next_reading` |

Dataset files under `site/*_data/` carry, in their `meta`, the code and input files that produced them.

## Limits

About 20 rebuilt Databricks quarters; run-rate, retention and segment figures stated as floors; downloads as
proxies for use, with Free Edition users since June 2025; fade rates borrowed from other companies. An automated
PyPI download source stopped in late August 2026, so download shares for the October quarter are biased down
for Databricks.

# Rebuild log: takeaways from each step of the revised plan (steps 4–10)

Each step states its approach, result and conclusion, and whether the next step's to-dos changed. Steps 1–3
are written up in DECISIONS.md (2026-12-06 rows),
research/phase0_tests.md (0.3), research/scorecard.md (0.4) and research/direction_contest.md (step 3).

Summary of steps 1–3 for reference:
- **Step 1:** the case's revenue chart stays a check; fitting it moves the Oct / Jan forecasts by at most 0.3%.
- **Step 2:** the five-company comps are worth about 17 / 10 independent dates and cannot separate models;
  the post-disclosure scorecard is fixed before the Q3 FY27 release.
- **Step 3:** on a 36-company reference class the registered rule picked C2 (median of six simple models);
  the base case is now Oct 2026 $8.44B (+76%), Jan 2027 $9.50B (+73%).

---

## Step 4. Which signals were most predictive

### Design (registered before running, 2026-12-06)

**A. Ranked signal table.** Every signal family tested in Steps 3, 3b and 4c, at its registered specification,
with: the comps panel result, the Databricks result, the four-quarter result where tested, and the sign
check (sign of the signal's coefficient fitted on all data, comps and Databricks). Tiers, in order:

1. **Predictive:** passes at least one registered test, and the sign is as expected on comps and on Databricks.
2. **Passes a test with the wrong sign:** a registered pass whose coefficient has the opposite sign on comps or
   on Databricks. Treated as chance (decision (a), 2026-12-06).
3. **Tracks the story, not predictive:** expected sign on comps and Databricks, but no registered pass.
4. **Not predictive:** no pass and the sign is wrong somewhere, or untestable.

Within a tier, rank by the share of Databricks draws in which the signal lowered forecast error.

**B. Signal-augmented variant, scored against the new base (C2).** For each tier 1 signal (and tier 3 as a
sensitivity, labelled as such):
- Variant: C2 + β × (signal growth − Databricks' own past average of the signal growth), where β is the
  signal's coefficient in the comps panel model (company intercepts + last relative growth + signal), fitted
  only on pairs whose target quarter ended on or before the forecast origin.
- The signal value is the one observed at target quarter − lead, and is used only if that quarter has ended
  by the target quarter (same-quarter signals are a nowcast, as in Step 3).
- Scored on the Databricks backtest origins (one and two quarters ahead where the lead allows), on all 4,000
  draws, with the Diebold–Mariano test of Phase 0.3 against C2.
- **The variant replaces C2 only if** p < 0.05 at one quarter ahead and its error is lower in at least 70% of
  draws. This does not reverse decision (a) unless that bar is met; a near miss stays a monitor.

### Result (run 2026-12-06, src/models/signal_rank.py)

Outputs: data/processed/step4/signal_ranking.csv, signal_augmented.csv.

**A. Ranked signal table (16 families, 441 registered tests behind it)**

| Rank | Signal | Tier | Comps panel best ratio | Databricks draws improved (1q) | 4q comps ratio | Sign check |
|---|---|---|---|---|---|---|
| 1 | SEC filings: companies naming a relationship | Predictive | 0.948 | 76% | 1.031 | expected on both |
| 2 | npm SQL client share | Passes, wrong sign | 0.974 | 82% | – | opposite on Databricks |
| 3 | PyPI client-library share | Passes, wrong sign | 0.890 | 72% | 1.075 | opposite on comps |
| 4 | PyPI desktop installs share | Passes, wrong sign | 0.980 | 8% | 0.858 | opposite on comps |
| 5 | Customer stories published | Tracks the story | 0.958 | 13% | 1.044 | expected on both |
| 6 | GitHub new repositories share | Tracks the story | 0.991 | 9% | 1.448 | expected on both |
| 7–16 | HN mentions, HN job posts, Wikipedia, SEC filing mentions, Google Trends, PyPI baskets, composite, HN employers, federal agencies, Tranco | Not predictive | 0.974–1.015 | 17–53% | 0.988–1.166 | opposite or not checked |

(Ratio below 1 means the signal cut forecast error on comps; the registered bar is 0.98.)

**B. Signal-augmented C2 on Databricks (4,000 draws)**

| Signal | Horizon | Origins | C2 error | C2 + signal error | Draws improved | DM p | Replaces C2? |
|---|---|---|---|---|---|---|---|
| SEC relationships (tier 1) | 1q | 22 | 3.82 pts | 3.63 | 98% | 0.17 | No (p ≥ 0.05) |
| SEC relationships (tier 1) | 2q | 21 | 5.71 | 5.50 | 99% | 0.08 | – |
| GitHub repositories (tier 3, sensitivity) | 1q | 22 | 3.82 | 4.95 | 0% | 0.09 | No (worse) |
| Customer stories (tier 3, sensitivity) | 1q | 21 | 3.87 | 3.85 | 47% | 0.95 | No |

### Conclusion

- **One signal is predictive by our rules: the number of companies naming a relationship with Databricks in SEC
  filings, two quarters ahead.** It passes the comps panel and the Databricks check with the expected sign.
  Added to C2 it lowers the Databricks error in almost every draw (3.8 → 3.6 points one quarter ahead) but by
  too little to clear the significance bar (p = 0.17). It stays a monitor. Its current reading would add about
  +0.5 points to C2's growth: a slight upside lean, not a change. Caveat (Step 3b): with investor mentions
  removed it narrowly fails the panel test, so part of it tracks fundraising.
- **Three signals pass a test only with the wrong sign** (npm, PyPI client share, PyPI desktop installs). That is
  the pattern chance produces in a small sample; decision (a) stands.
- **Mindshare signals tell the story but do not forecast it.** GitHub repositories and customer stories move with
  Databricks' rise, yet adding GitHub to C2 makes every draw worse.
- **For the deck, the answer to "which signals were most predictive":** revenue momentum itself, then peers'
  revenue growth; among alternative data, SEC relationship counts, at the margin. Developer downloads and
  mindshare are monitors.

### Does the next step change?

Yes, in scope. The augmented test shows the remaining gap is small (0.2 points of error), so step 5 starts with
the power test: a new source is worth collecting only if it could plausibly detect an effect of that size with
the history available. Sources that fail the power test become forward-only monitors without a backtest.

---

## Step 5. Alternative data closer to spend (power test first)

### Design (registered before running, 2026-12-06)

**Power gate.** A new source is collected and backtested only if it could plausibly be detected with the
Databricks history available.
- Required effect: the correlation between the signal and C2's one-quarter-ahead error on Databricks that a
  two-sided 5% test detects with 80% power at the number of usable origins n (Fisher z: r = tanh(2.80 / √(n − 3))).
- Plausible effect: the same correlation measured where data is plentiful, on the reference class (C2's
  one-quarter errors, 173 cases), using the closest free analogue of the source.
- Gate: go if the plausible |r| is at least the required r; otherwise the source becomes a forward-only monitor.

**Candidates.**
1. **Snowflake panel (2.1):** change in Snowflake's YoY growth during the target quarter (Snowflake's quarters
   end on the same dates as Databricks' and it reports first). Reference-class analogue: the same measure
   against every other company's C2 error.
2. **Hyperscaler cloud growth (2.2):** AWS, Azure and Google Cloud segment revenue are not in SEC's free XBRL API
   (segment facts are excluded). Analogue for the gate: change in the reference class's median YoY growth in the
   target quarter, leave-one-out, as a measure of market-wide cloud software spend.
3. **Databricks hiring (3.1):** already failed the history check in Step 4c (archived job boards readable for
   Databricks and one comp only). Forward-only monitor.
4. **Price versus volume (3.3):** descriptive, from research/pricing_history.csv: per-DBU list prices over time
   for the main compute types, and the forced Standard-to-Premium upgrades.
5. **Free Edition funnel (3.5) and demand-side hiring (3.2):** no usable history (Free Edition launched June
   2025). Forward-only monitors, with a measure and threshold defined here.

If a candidate passes the gate: the Step 4 augmented test (C2 + β × signal, β fitted past-only on the reference
class, DM against C2; replaces C2 only at p < 0.05 and lower error in at least 70% of draws).

### Result (run 2026-12-06, src/models/spend_signals.py)

Outputs: data/processed/step5/spend_power_gate.csv, spend_augmented.csv (empty: nothing passed), price_history_index.csv.

**Power gate**

| Source | Plausible r (reference class) | Databricks origins | Required r (80% power) | Gate | Observed r on Databricks (not used to decide) |
|---|---|---|---|---|---|
| Snowflake panel: change in Snowflake's YoY in the target quarter | −0.04 (104 cases) | 21 | 0.58 | Fails | **+0.55** (p ≈ 0.01) |
| Market / hyperscaler proxy: change in the reference class's median YoY | −0.23 (173 cases) | 22 | 0.57 | Fails | −0.04 |

At r = 0.23 a test would need about 150 independent Databricks quarters; at −0.04, about 5,000.

**Price versus volume (Premium list price per DBU)**

| Compute | First seen | Now | Change |
|---|---|---|---|
| All-Purpose (interactive) | $0.55 (AWS 2020, Azure 2022, GCP 2021) | $0.55 on all three | none |
| Jobs (classic) | $0.20 AWS, $0.22 GCP, $0.30 Azure | $0.15, $0.15, $0.30 | cut on AWS and GCP |
| SQL Serverless | $0.70 (2024) | $0.70 | none |
| Jobs Serverless | $0.35–0.45 (2024) | same | none |

### Conclusion

- **No new spend source clears the power gate, so none is backtested or added.** With about 20 Databricks
  quarters, a source would need to explain about a third of C2's errors to be detectable; the closest
  analogues explain almost nothing across the reference class.
- **One Databricks-specific pattern is worth watching: Snowflake.** Snowflake's growth changes do not predict
  other companies' errors, but on Databricks C2 has erred in the same direction as Snowflake's growth change
  (r = 0.55 over 21 quarters). Snowflake reported first for the October quarter and accelerated from 35% to 43%.
  Read with a Databricks-only fit (in-sample, not used), that points about 2 points of growth above C2's usual
  lean. It is an upside signpost, not an input: it failed the registered gate and could be a coincidence of
  shared customers in one cycle.
- **Growth is volume, not list price.** Per-DBU list prices have not risen since 2020 and were cut for classic
  Jobs. The one forced increase is the retirement of the Standard tier (interactive compute +37.5%): AWS and GCP
  in October 2025, Azure from October 1 2026, which falls in the quarters being forecast. Its size is unknown
  (Databricks does not disclose the Standard share), so it is a modest upside risk, not an adjustment.
- **Hiring, Free Edition and demand-side hiring stay forward-only monitors** (no usable history; step 6 defines them).

### Does the next step change?

Yes. Step 6 (monitoring design) adds two signposts found here: Snowflake's quarterly growth change (upside if it
accelerates, as it did for October) and the Azure Standard-tier retirement (October 2026 to January 2027).

---

## Step 6. Monitoring design (no scheduler)

### Approach

Kate decided against a scheduled refresh: the first weekly run would land after the Dec 9 presentation. Instead,
one table (data/processed/step5/monitors.csv, from src/models/monitors.py) lists every item to watch, each with
its current reading, the date the reading is as of, bull and bear thresholds fixed now, the case it informs,
and when the next reading arrives. Every reading is computed from data in the repository, and the whole
pipeline reruns with one command (step 10). The investor dashboard shows this table.

### Result: 12 monitors

| Monitor | As of | Reading | Lean |
|---|---|---|---|
| Databricks' Q3 FY27 release | Aug 13 2026 (last release) | not yet disclosed | Pending: scorecard thresholds >$8.8B (base), ≤$7.3B (miss) |
| Net-new run-rate in the quarter | Jul 31 2026 | record $1.00B; trailing-year average $0.84B | Pending: ≥$1.26B growth holds; base ~$1.04B; <$0.84B fade |
| Snowflake's growth change (reports first) | Oct 31 2026 | 35% → 43% | Bull |
| Peer revenue growth | Oct 31 2026 | 27% → 29% → 30% | Bull |
| SEC relationship share (the one predictive signal) | Oct 31 2026 | YoY +15 log points; +0.5 pts to C2 if applied | Bull |
| PyPI client share | Oct 31 2026 | +2% YoY after −10% | Bull (PyPI series break, Aug 2026) |
| AI share of Databricks downloads | Oct 31 2026 | 7.0% from 8.8% | Neutral |
| Early-warning rules (desktop, dbt, SEC, GitHub, HN) | Oct 31 2026 | 3 at Watch | Bear |
| Net revenue retention | Jan 31 2026 | >140% | Bull |
| Azure Standard-tier retirement | Nov 12 2026 | in effect from Oct 1 2026 | Bull (modest, unsized) |
| Free Edition funnel (desktop installs share) | Oct 31 2026 | 3.2% from 2.2% | Monitor only |
| Demand-side hiring (HN job posts share) | Oct 31 2026 | 2.7% from 8.0% | Monitor only |

### Conclusion

- **The monitors lean mildly to the upside for the October quarter:** Snowflake, peers, SEC relationships and
  the Azure price change all point up; the early-warning rules point down (desktop, dbt and HN at Watch).
  None of this moves the forecast; it says the risk around C2 is a little more on the upside for October.
- **The decisive monitor is the Q3 FY27 release itself** and the net-new figure it implies, read through the
  scorecard fixed in step 2.
- **Monitoring without a scheduler is enough for the case:** every series carries its as-of date, and the
  thresholds are set before the next readings exist.

### Does the next step change?

No. Step 7 ties the debates and risks to these monitors as their signposts.

---

## Step 7. The "why": debates and risks tied to signposts

### Approach

src/models/why_checks.py writes three tables to data/processed/step5/:
- why_segments.csv: the segment check, which uses Databricks' disclosed product-line run-rates at fiscal
  quarter-ends against the rebuilt total over the same span. It is a cross-check only: the lines are stated
  floors and may overlap.
- why_growth_split.csv: the growth-split check, the retention the base case implies if new customers add a
  peer-like 5–15 points.
- debates.csv: six investor debates, each with the bull view, the bear view, our view and the step 6 monitors
  that will settle it.

### Result

**Segment check (on stated floors; indicative)**

| Line | Latest | Share of total | Share of net-new over the span |
|---|---|---|---|
| AI products | >$1.4B (Jan 2026) | about 26% | about 58% of net-new, Oct 2025 → Jan 2026 |
| Data warehousing | >$1.5B (Jul 2026), >100% YoY | about 20% | about 19%, Oct 2025 → Jul 2026 |
| Lakebase | >$0.1B (Jul 2026) | about 1% | n/a (first figure) |

**Growth split implied by the base case:** with new customers adding 5–15 points (the comps added −6 to +17
points since 2024), C2's growth implies retention of about 161–171% for October and 158–168% for January. That
is down from the 168–178% inferred for Jan 2026, and well above the >140% floor Databricks discloses.

**Debates (debates.csv)**

| Debate | Our view | Signposts |
|---|---|---|
| Is the acceleration durable or a peak? | Slight cooling: 76% in October, 73% in January; net-new just above the record | Q3 release, net-new, AI share |
| Share from Snowflake, or the same wave? | Both, near term; Snowflake's acceleration is an upside signpost for Databricks' quarter | Snowflake, peers |
| Can it avoid a consumption optimisation cycle? | The base implies retention of 158–168%; a disclosure below 140% breaks it | NRR, early warning, PyPI share |
| AI-cycle exposure? | A margin risk more than a two-quarter revenue risk | AI share, SEC relationships |
| Price or volume? | Volume: list prices flat since 2020; forced upgrades add modest, unsized upside to Q3–Q4 FY27 | Azure Standard retirement |
| Can the numbers be trusted? | Judge on net-new and on January; scorecard fixed in advance | Q3 release, net-new |

### Conclusion

- **The why behind the forecast:** growth has moved onto newer products. On the stated floors, AI and
  warehousing account for a large share of recent net-new run-rate. Existing customers spending more still
  supply most growth, and list prices have not risen, so it is real usage.
- **The base case is internally consistent.** Its implied retention (about 160–170%) falls from today's level
  but stays far above the disclosed floor. Its net-new sits just above the record.
- **The main risks have signposts:** a retention disclosure below 140%, the early-warning rules (three at
  Watch now), and Snowflake decelerating. The October release is a weak test; January separates the cases.

### Does the next step change?

No. Step 8 re-checks the headline numbers independently, now including C2, the segment shares and the
implied retention.

## Step 8 · Independent re-check of the headline numbers (2026-12-06)

### Design

A separate agent, given only the claims and the repository, recomputed 14 headline numbers from the raw and
processed files with its own code and changed nothing. The claims covered: the Jul 2026 jump-off, record
net-new, C2's quantiles and point, the C2 median arithmetic, the B1 point, the contest sample and errors, the
Diebold-Mariano tests, Snowflake's latest growth from the raw SEC facts, the Phase 0.3 comps test, the largest
floor-to-rebuild gap, the segment shares, the scenario base rates, the chart sensitivity and list prices.
Scratch scripts: the session scratchpad (audit/a1.py to a5.py), not committed.

### Result

All 14 reproduce. Claim 9 (comps B1 vs M1: p = 0.51 / 0.61) reproduces exactly only when quarters are bucketed
by the plain calendar quarter; with the reference-class mapping (quarter-end minus 45 days) it gives 0.44 / 0.50.
Not significant either way. It also raised eight labelling and consistency issues:

| # | Issue | What we did |
|---|---|---|
| 1 | The chart sensitivity's "Base" was still B1 | Fixed: sensitivity_provided.py now reruns C2 (by pointing the contest code at the refitted draws), B1 and M1. C2 moves by 0.1% or less in Oct and Jan; B1 by up to 0.4% (MCMC noise between refits); tab 2g and DECISIONS updated |
| 2 | Three M1 figures for Oct 2026: 7,945 (M1 refitted on the reference class, inside C2), 8,305 (Step 5 M1 point median) and 8,393 (Step 5 M1 distribution median) | Labelled. The named downside is the Step 5 M1 distribution median ($8.39B), the same basis as C2's headline. The reference-class M1 appears only inside C2 |
| 3 | Two C2 figures: distribution median $8.44B / $9.50B and point median $8.53B / $9.63B | Headlines use the distribution median, the same basis as the ranges; stated on tab 4 and in every deliverable |
| 4 | Oct 2025 rebuilt median $4,787.6M is 0.26% under the ">$4.8B" floor (P90 $4,852M) | Kept. Floors enter the rebuild as soft one-sided constraints with headroom, so a median a hair under a floor is allowed; noted, not refitted |
| 5 | Calendar-quarter mapping differs between the five-comp DM test and the reference-class tests | Noted. The five-comp test is superseded by the contest; conclusion unchanged |
| 6 | databricks_quarterly.csv has Oct 2026 and Jan 2027 trend rows that look like forecasts | They are the Step 2 trend extrapolation (the registered nowcast). Deliverables read forecasts only from step5/forecast*.csv; the dashboards label the trend rows "trend extrapolation" |
| 7 | Contest "points" are log points of YoY growth | Labelled "log points" in the contest table and deliverables |
| 8 | pricing_history.csv has "2026-12-05 (live)" in its date column | Left as is (parsed with the first 10 characters) |

### Conclusion

The headline numbers are right. The fixes are about labels and one stale baseline. Deliverables use one
basis throughout: C2 distribution medians ($8.44B / $9.50B), growth holds ($8.66B / $9.93B) and the downside
($8.39B / $9.23B), with C2's 80% ranges.

### Does the next step change?

Yes, in two small ways. Every deliverable states the headline basis (distribution median) and labels errors as
log points. The analyst dashboard's tab 4 is rewritten for C2 before the investor dashboard and deck are built,
so all three read the same files.

---

## Step 9 · Deliverables rebuilt on one basis (2026-12-06)

### Design

Three deliverables read the same processed files, so no number can differ between them:

- **Investor dashboard** (seven pages): src/site/export_investor.py writes site/investor_data/iv_*.json ($M); page
  sources in site/investor/.
- **Presentation deck** (ten slides): site/deck/gen.py reads site/investor_data and two step 4 files and writes the
  slide files; site/deck/preview.js renders them locally and flags overflow.
- **Investment memo**: a shared doc written from the same files.

Basis throughout: C2 distribution medians ($8.44B / $9.50B), growth holds ($8.66B / $9.93B), the downside
($8.39B / $9.23B) and C2's widened 80% ranges; contest errors labelled log points.

### Result

- All three are published and private to the owner. The dashboard and deck render without errors or overflow
  in local checks.
- A consistency sweep found one stale statement: finding f6 on the analyst dashboard still called B1 the base
  case. Fixed at its source (export_step4b.findings) and republished.
- The repository's copy of the analyst page had drifted from the live page (tab 4 had been rewritten for C2
  live). The repo copy now matches the live files.
- Wording fixes found in review: contest model labels, the signal column definition, and a watch-slide
  threshold that had no registered source (replaced with the registered monitor values).

### Conclusion

The story is the same everywhere: growth cools slightly from 83%; run-rate is about $9.5B by January; the call
rests on momentum and disclosures; alternative data explains where growth comes from and serves as monitors.

### Does the next step change?

No. Step 10 proceeds as planned: history scan, README, one-command rebuild, then the repository-access question.

---

## Step 10 · Repository hygiene, README and one-command rebuild (2026-12-06)

### Design

- **History scan.** Every commit on every branch was checked for token patterns (GitHub, Google API keys), any
  file named like an environment file or the brief, verbatim phrases from the brief, the requesting firm's name,
  and email addresses. Author emails were checked too.
- **README.** Covers the call, the deliverables, rebuild steps, folder layout, data rules, a data dictionary for
  the main files and the limits.
- **One-command rebuild.** `uv run python -m src.pipeline` runs 30 steps in dependency order: ground truth,
  features, signal screens, forecast and contest, monitors, dashboard exports and the deck. `--with-rebuild` refits
  the run-rate reconstruction (MCMC); `--fetch` re-collects public sources and is never part of the default run.
- **Test.** A fresh clone of the repository ran the pipeline end to end, and every output was compared with the
  committed file.

### Result

- **No secrets, brief text or firm name in any commit.** Only `.env.example` (placeholder values) was ever
  committed. Every commit author is the GitHub no-reply address.
- **One open item.** Two commits from Dec 5 contain public contact emails of third parties, taken from YouTube
  video descriptions in a raw sample. HEAD has been redacted since commit 4803bc9. Removing them from history
  needs a history rewrite and a force push, so it waits for Kate's decision. It matters only if the repository is
  made public.
- **The rebuild reproduces exactly.** The clean run took 1.2 minutes. Every rebuilt data row matches the
  committed files. Twelve analyst-dashboard datasets differed only in their metadata, which embeds the exporter's
  code (the code changed after the last export); those are now refreshed. A gzip file differed only in its header
  timestamp. `uv run pytest`: 111 passed.

### Conclusion

The repository rebuilds every number in the deliverables from committed data with one command, and the history
holds no secrets or brief material.

### Does the next step change?

No. What remains is Kate's decision on repository access (keep private and add collaborators, or make public;
if public, first rewrite the two commits above), and the sharing settings of the four artifacts.

---

## Follow-up · Analyst dashboard readability pass (2026-12-06)

### Approach

An independent read of the whole analyst dashboard, from the point of view of an analyst lead catching up with
little time, listed stale statements, unexplained jargon and gaps in the story. The fixes:

- **A "Start here" tab, opened by default.** The question and the answer, how to review (10 minutes, 30 minutes,
  full), the five-stage workflow, one card per stage (problem, what we did, what we found, decision and why,
  where to check), the ten decisions that matter, weak points and a glossary of twenty terms.
- **Every section labelled Essential or Reference**, so a reader in a hurry knows what to skip.
- **Stale statements corrected at their source.** Exporters no longer label npm and PyPI "used in the forecast"
  or "sign under review"; the SEC relationship result (3.82 → 3.63 points, p = 0.17, monitor) now appears in
  tab 3; p-values read 0.0025 everywhere; internal step numbers are replaced by plain names; the page title asks
  the case question instead of "is growth accelerating?". Tab 2 says how the accelerating history squares with a
  cooling forecast, and 2h says which forecast is scored.
- In-page links now open the tab that holds their target.

### Result

Eight datasets changed in their rows (labels and text only; no number changed) and were re-uploaded. The page
text was updated in 67 small edits; the live page and site/index.html are identical. `uv run pytest`: 111 passed.

### Conclusion

The analyst dashboard can now be read top-down by someone new to the case: Start here gives the whole workflow
in ten minutes, and every essential section agrees with the final result.

## Follow-up · Competition charts on the rebuild basis (2026-12-07)

### Approach

Section 1d's "caught Snowflake", "share of the peer group" and "at the same size" charts used the case's annual
series, a hard-coded $7.0B row for 2026 and hand-collected headline floors (growth_at_scale.csv had no
generator). They now use the rebuilt run-rate, like the rest of both dashboards:

- `src/features/growth_at_scale.py` (new, in the pipeline): YoY in the first fiscal quarter each company's
  run-rate reached $1B to $7B. Comps from SEC quarterly revenue x 4; Databricks from the rebuild median,
  observed quarters only (through Jul 31 2026).
- `src/features/peer_history.py`: Databricks year-end values come from the rebuild (quarter ending each Jan 31;
  Jul 31 2026 for 2026) instead of the provided series and the hard-coded row. It also writes the dashboard copy.
- The investor dashboard's Competition page gains two charts (`iv_scale`, `iv_peer_rr` from export_investor):
  growth at equal scale, and quarterly run-rate against Snowflake and Teradata. The peer-share chart stays on the
  analyst dashboard only, because the peer group changes over time (Snowflake enters 2019, Cloudera leaves after
  2020, Confluent after 2025); 1d now says so.

### Result

- Databricks at each threshold (rebuilt): 75% at $1B, 58% at $2B, 60% at $3B, 54% at $4B, 68% at $5B, 76% at $6B,
  83% at $7B. Snowflake was faster at $1B (104%); past $3B no comp topped 36%.
- Databricks' share of the peer group: 4% (2018) to 35% (2026); was "3% to about a third".
- Databricks passed Snowflake in the quarter to Jan 2026 ($5.47B against $5.14B); Snowflake's Oct 2026 quarter
  ($6.94B) is still below Databricks' Jul 2026 ($7.41B).
- Snowflake's $3B and $5B crossings move one quarter earlier than the hand-collected file (the generator counts
  derived Q4 quarters); its growth there reads 31.5% and 30.1% instead of 32.9% and 33.5%.
- `uv run pytest`: 111 passed. Both pages render without errors in the local harness.

### Conclusion

Every competition chart on both dashboards is now built from the same rebuilt run-rate, by code in the pipeline.
The conclusions hold: Databricks has passed Snowflake and grows far faster than any comp did at the same size.

## Follow-up · Cross-deliverable chart and freshness check (2026-12-07)

### Approach

Every analyst-dashboard chart was checked against the investor dashboard and the deck: is it worth showing an
investor, and is it on the latest data and the rebuild basis? Data freshness was checked source by source:
every peer's latest filed quarter is loaded (Snowflake, MongoDB and Elastic to Oct 2026; Datadog and Teradata
to Sep 2026), the event list runs to Nov 20 2026, and a web search found no Databricks disclosure after the
Aug 13 2026 release (third-party run-rate trackers stay out, by design).

### Result

- Investor dashboard gains two analyst charts: stated net revenue retention by company (Go-to-market page;
  peers 111–129% now, Databricks "above 140%" since FY24) and the SEC relationship share (Adoption page; the
  one signal with the expected sign; Databricks 35% against Snowflake 43%, from a gap of about 40 points).
- Deck gains slide 5, Competition: growth at equal scale (bars, Databricks against the fastest peer at each
  $1B mark) and the run-rate pass (Jan 2026 quarter, $5.47B against $5.14B). Later eyebrows renumbered 6–11.
- Analyst 1d YoY chart now draws Databricks from the rebuild (line), with the stated floors as open circles;
  the event chart now shows events through Dec 2026 (the Nov 2026 $225B talks were cut off); two stale slide
  references fixed.
- Left analyst-only on purpose: peer share (group changes over time), cost structure (no Databricks figures),
  the per-signal panels and archive, model diagnostics. The rest of the deck already matched the latest data:
  its numbers are read from the same exports as the investor dashboard.
- `uv run pytest`: 111 passed. All pages render without errors in the local harness.

### Conclusion

The three deliverables now show the same competition and retention evidence on the same data, and nothing on
them is older than the latest public filing or disclosure.

## 2026-12-07: investor dashboard rebuilt as four tabs

### Approach

Reorganised the investor dashboard around the four questions an investor asks, in order: where the run-rate
is going (The call), why the growth lasts (Why it lasts), what would change the view (Signposts), and why to
trust the numbers (How we know). Every number on the page is still read from the iv_* exports; the new
elements (base-case bars on the run-rate-added chart, the three-cases table, the October-release bands and
the signpost status) are computed in the page from iv_headline, iv_scen, iv_scorecard and iv_monitors.
The seven-tab version is archived in archive/investor_7tabs/.

### Result

- Tab 1 leads with the call ($9.50B by January 2027, up 73%), four KPIs, the forecast fan, run-rate added
  with the base case for Oct and Jan, the three cases with what each needs, and the October bands fixed on
  Dec 6 (base and downside round to the same headline, so January decides).
- Tab 2 has three drivers, each with verdict, evidence, the strongest argument against and our view, linked
  to a signpost: existing customers (retention chart, implied 158–168%), new products (product-line table),
  share gains (growth against peers and growth at the same size).
- Tab 3 lists the five signposts with status (two Pending, three Supports the call) and the met download
  warning, marked "Against the call, with a data caveat", with the SEC and download charts.
- Tab 4 covers the rebuild, the model contest and the alternative-data tests, with limits and sources.
- `uv run pytest`: 111 passed. All four tabs render without errors in the local harness; live files updated.

### Conclusion

The investor view is shorter and argues in one direction: call, reasons, tests, method. Nothing was deleted
from the analysis; the cut charts remain on the analyst dashboard. The deck's walk-through slide still names
the old tabs and will be updated with Kate.

## 2026-12-07: investor dashboard, bullets and shorter titles

### Approach

Kate asked for bullets wherever a paragraph ran to two or three lines, and shorter titles, because investors
read differently from an analyst. Every long lede, verdict and caption became two to four short bullets; the
two-line tab titles became a short title with the detail in bullets or a subtitle. No numbers changed.

### Result

All four tabs render without errors; live files/index.html v11.

### Conclusion

Each tab now reads as a short title plus scannable bullets. The two remaining analyst-dashboard references
wait on Kate's decision about whether that dashboard is shown.

## 2026-12-07: no deck; four additions to the investor dashboard

### Approach

Kate decided against a slide deck; the dashboard carries the presentation. Four items the brief asks for, or
the deck held, were added to the dashboard: the verdict word, the growth equation, approach and key
assumptions, and the paid data that would help most (new export iv_paid from the Step 4 list).

### Result

- Header and tab 1 title now say "decelerating gently" (83% in July to about 73% by January).
- Driver 1 shows 68 points = at least 40 from existing customers + at most 28 from new, computed in the page
  from iv_history and iv_nrr.
- Tab 4 lists the approach (six models, median) and four key assumptions, and a "Data we would buy next" table.
- All tabs render without errors; live index v18, iv.js v14, dataset iv_paid added.

### Conclusion

The dashboard now answers the brief's three requested items directly (outlook, approach and assumptions,
predictive signals). Open: where the alternative-data signal map goes (Kate to choose).

## 2026-12-07: Signal map on tab 4; Methods dashboard link

### Approach
Exported iv_sigmap from the step 3 signal register and test results (ten rows, plain result labels), placed it at the top of tab 4 ("Data and method"), and linked the analyst dashboard as the Methods dashboard.

### Result
Tab 4 now opens with what we track, which driver each signal stands for, and how it tested; the ranking table follows. Rendered without errors; live dashboard updated.

### Conclusion
The alternative-data package is visible to investors in one table. Open: condensing and renaming the Methods dashboard, and how to share the repo and both dashboards (Kate to choose).

## 2026-12-07: Methods dashboard condensed

### Approach
Kept the four-tab order. Start here now opens with a memo; each section keeps its conclusion and one exhibit, and the approach and detail sit behind "Show approach" / "Show workings". Archived the previous version first, and published a private static snapshot of it for Kate.

### Result
About 12 exhibits are visible across the four tabs instead of about 108 cards. Rendered locally without errors; the live page received the same edits.

### Conclusion
A reviewer can read the argument in a few minutes and open the workings where they want to check. Next: final review of both dashboards, then the public repo, GitHub Pages and PDFs (Kate's last step).

## 2026-12-08: Investor dashboard plain-language pass

### Approach
Answered Kate's tab-by-tab review comments with edits to the page and two new charts drawn from existing datasets (iv_history, iv_fan, iv_segments); no new data.

### Result
Tab 1 adds the run-rate definition, why run-rate added turns before YoY, a YoY chart and a plain October explanation. Tab 2 replaces the product table with a chart. Tab 3 is "What to watch", with the early-warning rule spelled out. Tab 4 explains out of sample, look-ahead, the 4,000 histories and each model. Rendered without errors; live dashboard updated.

### Conclusion
The investor view can be read without method vocabulary. Next: update the presentation script, then Kate's final review.

## 2026-12-08: External review, items 5-8

### Approach
Checked each point against the data before changing anything: the early-warning record, the scenario percentiles, the AI statements and the Snowflake basis.

### Result
Early warning stays fired, with its timing stated, an action written in advance and a revised rule from January. Bear and bull are now labelled as range edges. AI's share of growth is about 28% over two stated figures (not 58% on two floors). Databricks passes Snowflake in the quarter to January 2026 on Snowflake's basis too. Both dashboards and the script updated; rendered without errors.

### Conclusion
The call is unchanged. The new-products driver is softer: AI grows a little faster than the business rather than supplying most of the growth.

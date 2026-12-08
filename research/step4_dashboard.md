# Step 4: signals tab in the dashboard

Written 2026-12-06, before the tab was built. Code: `src/site/export_step4.py` (datasets) and `files/sig.js` in the dashboard artifact (drawings).

**Conclusion (planned).** Tab 3 shows every alternative-data signal in one of three tiers, approved by Kate on 2026-12-06. Each signal carries the label its tests earned. Exhibits that are tracked but not used in the forecast get an early-warning rule, fixed here before any status is computed.

## 1. Tiers

| Tier | Signals | Role |
|---|---|---|
| **Used in the forecast, at the margin** | npm `@databricks/sql` share of peers (QoQ, extended protocol); PyPI client-library share, pip (YoY, original protocol) | Step 5 point forecast, each labelled with its evidence |
| **Medium-term indicator** | PyPI desktop installs, share of peers | Passes the 4-quarter test on comps; step 5 scenario narrative only |
| **Core exhibits, tracked, not predictive** | dbt adapter share (pip), SEC filing mentions share, GitHub new-repository share, Hacker News mentions share | Monitor the share-taking thesis; early-warning rule below |
| **Context, with caveats** | Databricks open roles (Greenhouse snapshot), HN job posts share, federal contract awards, Wikipedia views vs median peer, Google Trends share | Shown with the caveat that limits each |
| **Not tracked as signals** | Stack Overflow after 2023, YouTube upload counts, raw absolute counts, `databricks-connect` downloads (no peer-share version: no comp analogue, and its only denominators are the distorted all-PyPI totals) | Shown once, as the platform-shock exhibit and the left-out table |

## 2. Early-warning rule for core exhibits (fixed before computing)

**Measure.** Databricks' share of its peer group in each fiscal quarter, for the four core exhibits plus the medium-term indicator. Only complete quarters count (all three months of data).

**Status of the latest complete quarter:**
- **Warning:** the share is below its lowest value of the previous four quarters. The uptrend has broken.
- **Watch:** otherwise, the share is lower than in the previous quarter, or lower than in the same quarter a year earlier.
- **On track:** otherwise.

**Why this rule.**
- These series are noisy quarter to quarter, so a single down quarter is only "watch".
- A fall below the whole previous year's range is rare in an uptrend. It is the move that would question the thesis that Databricks keeps taking share.

**Limits.**
- The rule is descriptive and untested as a predictor; that is the point of this tier.
- The status is computed on the page from the same rows the charts draw (a calculation readers can inspect), so it updates whenever the data is refreshed.

## 3. Result (built 2026-12-05)

**Conclusion:** the dashboard's Tab 3 now shows all three tiers. None of the five monitored exhibits is at Warning. Three are at Watch (PyPI desktop, dbt, Hacker News) and two are On track (SEC, GitHub).

**Approach:** `src/site/export_step4.py` writes nine datasets to `site/step4_data/` from the step 3 outputs. `site/sig.js` draws the tab and computes the early-warning status on the page from the same rows the charts draw. A local headless-Chrome render at 1240px and 420px wide showed no script errors, no empty drawings, no missing values and no horizontal overflow.

**Result, latest complete quarter (Q3 FY27), Databricks' share:**

| Exhibit | Share | Previous quarter | Year ago | Low of previous 4 | Status |
|---|---|---|---|---|---|
| PyPI desktop installs | 3.2% | 3.5% | 2.2% | 2.2% | Watch |
| dbt adapter share | 40.4% | 42.4% | 33.3% | 33.3% | Watch |
| SEC filing mentions | 36.5% | 33.9% | 34.7% | 33.9% | On track |
| GitHub new repositories | 22.2% | 17.9% | 12.7% | 12.7% | On track |
| Hacker News mentions | 15.0% | 17.4% | 16.7% | 9.2% | Watch |

Each Watch is a one-quarter dip from a high, still above the year-ago level. The rule has not been tested as a predictor, so a single Watch is not a finding.

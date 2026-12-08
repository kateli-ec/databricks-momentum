# Memo tracker: items the final memo must include

A running list. Add items as we go; tick when they land in the draft. Each item says **what** to include and **why** it matters to an investor reader.

Memo shape (target ~2 pages): (1) the call + outlook table, (2) what Databricks is (short), (3) 3–4 supporting exhibits, (4) signals chosen / rejected + ranking, (5) method + validation, (6) limitations and what would change our view, (7) what paid data would add.

---

## 1. Framing and definitions

- [ ] **Use net-new ARR (run-rate) as the momentum measure, not revenue or YoY growth alone.** Explain the difference in plain language:
  - **Revenue (recognised, GAAP)** is what was earned over a period: backward-looking, and for Databricks only known for whole fiscal years ($1.0B FY23, $1.6B FY24, $2.6B FY25). It lags the business by up to a year.
  - **ARR / revenue run-rate** is a snapshot: the current quarter's (or month's) revenue × 4 or × 12. It shows the size of the business *today*. Databricks bills on consumption, so its "run-rate" is annualised usage, not contracted subscriptions. It is closer to "revenue run-rate" than to a SaaS ARR, and can fall if customers use less.
  - **Net-new ARR** = run-rate at the end of the period − run-rate at the start. It is the *amount* of new business added in a quarter: the purest momentum gauge.
  - **YoY growth %** = run-rate ÷ run-rate a year ago − 1. It mechanically falls as the base gets bigger, and depends on how strong the year-ago quarter was. YoY can decline while net-new ARR is still rising (e.g., the quarter ended Oct 2025 added ~$0.8B, a hard comparison for Oct 2026).
  - **Why it matters:** "accelerating vs decelerating" should be judged on net-new ARR (and sequential growth), with YoY reported as the familiar derived number. State this definition in the first paragraph so the call is unambiguous.
- [ ] **State the definition used:** "ARR" in this memo = company-disclosed revenue run-rate at Databricks fiscal quarter-ends. Flag that the brief's chart uses calendar year-ends and likely mixes third-party estimates.
- [ ] **Fiscal calendar note:** FY ends Jan 31; Q1 Feb–Apr, Q2 May–Jul, Q3 Aug–Oct, Q4 Nov–Jan. "Q2 FY27" = quarter ended Jul 31, 2026.
- [ ] **Company figures are floors** ("surpassed $7B", ">80%"). Derived growth rates carry a few points of error. Run-rates are management-defined, unaudited and timed with fundraises.

## 2. What Databricks is (context investors need)

Keep to ~one paragraph + one small table. Include:
- [ ] **One-line description:** a data and AI platform ("lakehouse") where companies store, process, query and build AI on their data. Runs on AWS, Azure and Google Cloud.
- [ ] **How it makes money:** consumption billing in DBUs (pay for compute used, per second), with committed-use discounts. Revenue tracks *workloads running*, not seats, which is why usage-type alt-data (connector downloads, pipelines) is the right lens.
- [ ] **Azure Databricks is sold and billed by Microsoft** (first-party Azure service). Partner and competitor (Fabric) at once; cloud revenue split is undisclosed.
- [ ] **Product lines and their scale** (latest disclosure):
  - Data engineering / Lakeflow: the core, largest, not separately disclosed
  - Databricks SQL / data warehousing ("Lakehouse"): >$1.5B, >100% YoY (Jul 2026)
  - AI (Mosaic AI, Agent Bricks, model serving): $1.7B (Jun 2026, CNBC)
  - Lakebase (serverless Postgres, from the ~$1B Neon deal): >$100M
  - Governance (Unity Catalog), open source (Spark, Delta Lake, MLflow) as top of funnel
- [ ] **Scale snapshot:** >$7B run-rate, >80% YoY (Q2 FY27); >1,000 customers >$1M; >100 >$10M; 20,000+ organisations; NRR >140% (last disclosed Feb 2026); FCF positive (TTM, "adjusted").
- [ ] **Valuation path:** $62B (Dec 2024) → $100B+ (Sep 2025) → $134B → $190B (Aug 2026, ~27x run-rate); talks reported at ~$225–232B (Nov–Dec 2026). No IPO in 2026 per the CEO.
- [ ] **Product lines as Databricks prices them** (7 lines: Data Engineering $0.15/DBU, Data Warehousing $0.22, Interactive $0.40, Operational DB/Lakebase $0.069/CU, AI $0.07, Genie $0.07, Platform). Use these names, not our earlier mapping. Source: databricks.com/product/pricing.
- [ ] **Tier history and Standard retirement:** list prices per DBU are flat since 2020; Standard retired (AWS/GCP Oct 2025, Azure Oct 2026) = +37.5% on all-purpose compute for those customers; jobs carve-out ambiguous. Say plainly that this is a per-unit uplift: the revenue affected is unknown (Standard share of DBUs undisclosed). Illustrative bound only: if 5–10% of run-rate was Standard interactive compute, +2–4 pts to YoY for four quarters after each switch. Sources: research/pricing_notes.md.
- [ ] **Peer share exhibit:** Databricks' share of the public data-platform peer group rose from ~3% (2018) to ~34% (2026), level with Snowflake; hyperscalers excluded (undisclosed).
- [ ] **Competitive set in one line:** Snowflake (closest, the only clean public comp), hyperscaler-native tools (BigQuery, Fabric, Redshift), and consumption-software peers (MongoDB, Datadog) as read-across.
- [ ] **Zoom-in competitors (final):** Snowflake = primary comp (same size ~$6.9B run-rate Oct 2026, same quarter-ends, consumption); MongoDB + Datadog = signal validation; BigQuery (downloads) + Fabric (qualitative) = share watch; Elastic, Palantir, ClickHouse, Teradata, Confluent = context only. Test: public quarterly revenue AND a free signal measured like Databricks'.

## 3. The market backdrop (the "why")

- [ ] **The category is re-accelerating.** Snowflake product revenue growth went 30% → 34% → 37% → 45% over the last four quarters. Azure is at +48% and AWS at +39%. Big-tech 2026 capex is ~$725B.
- [ ] **So the question is share, not just growth.** Databricks at ~$7B grows ~2x Snowflake at the same scale. Separate the tide (category) from share gain (Databricks vs Snowflake on identical alt-data metrics).
- [ ] **Growth-at-scale exhibit:** YoY growth when each company crossed $1B / $3B / $5B+ run-rate (Databricks vs Snowflake, Datadog, MongoDB). Shows Databricks is an outlier at its size.

## 4. Things that could flatter or distort growth (must mention)

- [ ] **Standard-tier retirement** (AWS/GCP Oct 2025, Azure Oct 2026) works as a price increase, which may inflate 2026 growth vs underlying usage.
- [ ] **AI-agent query volume** lifts consumption but compresses gross margin (CEO: margin "will go lower"). Growth quality question.
- [ ] **AI customer concentration risk** (Datadog's Q4 guide cut on its largest AI customer is the cautionary read-across).
- [ ] **Acquisitions:** ~10 tuck-ins in 2025–26 (Neon, Tecton, Mooncake, Panther, Electric...). Small revenue contributions, but they break some alt-data series (e.g., Neon packages).

## 5. Data and method items

- [ ] **Why PyPI downloads must be deflated:** total PyPI downloads grow ~1.8x per year, close to Databricks' own growth rate. Raw download growth is mostly platform inflation.
- [ ] **Why `databricks-sdk` is not used raw:** it is a dependency of MLflow (`mlflow-skinny`), so it tracks MLflow installs, not Databricks customers.
- [ ] **CI/automated downloads are a feature:** production pipelines installing connectors on every run sit close to "running, paid workloads".
- [ ] **Signals chosen vs rejected**, with one-line reasons (see `research/step1_checkpoint.md`). Report how many signals were tested (guard against data-mining).
- [ ] **Validation on public comps** (Snowflake, Datadog, MongoDB, Elastic): does download growth lead revenue growth out of sample? This is how "most predictive" is determined.
- [ ] **Baselines** (constant growth, fading growth, constant net-new ARR), and whether the signal model beats them. "It doesn't" is a valid, reportable result.
- [ ] **Densified target:** ~10 observed quarterly points + prior-year points implied by stated YoY, with cross-checks (implied Jul 2022 ≈ $1.0B vs reported $1B).

## 5b. Rebuilt ARR ground truth (Step 2)

- [ ] **Headline:** disclosed ">$7B, >80%" (Q2 FY27) is a floor; the rebuild puts Q2 FY27 at ~$7.4B (80% range ~$7.3–7.5B), because ">80% YoY" on top of ">$4B" a year earlier forces at least ~$7.3B. Use rebuilt figures, show ranges.
- [ ] **Momentum call evidence:** net-new ARR ~$0.4B/qtr (Q2 FY26) → ~$1.0B/qtr (Q2 FY27); YoY trough 54% (Q2 FY26) → ~83%. Accelerating on both measures. Quarter-level net-new between disclosures is inferred (wide ranges).
- [ ] **Why rebuild (one paragraph):** disclosures are floors of uneven precision, sparse, partly on press dates; growth rates are floors; "run-rate" undefined (switched from ARR in 2022).
- [ ] **Validation exhibit:** Snowflake test (Databricks-style degraded statements → rebuilt within ~1.3% vs ~6% for straight lines; 80% ranges cover ~92% of quarters). FY25 revenue holdout. Management forecasts beaten.
- [ ] **Definition finding:** disclosures alone overshoot recognised revenue under both definitions; month x 12 fits better. Run-rate may run a few % above revenue, or growth ran above stated floors.
- [ ] **Disclosure-timing test** (leave-one-out): report result in one line.
- [ ] **Drivers:** NRR ≥140% ⇒ existing customers supplied at least ~60–70% of yearly net-new; share falling as growth outruns the NRR floor. $1M+ customers 300 → 1,000 (Jul 23 → Aug 26); run-rate per $1M+ customer ~$5.3M → ~$7.6M. Core (non-SQL/AI/Lakebase) still growing ~78% (assumes no overlap).
- [x] **Audit corrections** to the hand-checked table (5 rows): approved by Kate and applied 2026-12-05 (src/build_ground_truth.py CURATION/OVERRIDES/EXTRA). Reconstruction unchanged (it already used the audited rows).
- [ ] **Run-rate definition lead:** TechCrunch (Aug 12, 2022): Databricks "looks at quarterly earnings and calculates a yearly run rate", i.e. quarter x 4 in 2022. The rebuild uses month x 12 because it fits FY revenue better. Decide whether the definition changed over time.
- [ ] **Pre-registered nowcast** (trend-only) for Q3 FY27; compare with the mid-December disclosure.
- [ ] **Gross margin context:** 85% (Q2 FY24) → reported 74% (Nov 2025) → "will go lower" (Jun 2026).

## 6. Outlook items

- [ ] Bear / base / bull run-rate for Oct 31, 2026 (nowcast: not yet disclosed), Jan 31, 2027 and Jul 31, 2027, each with implied YoY and net-new ARR.
- [ ] Reference point for the nowcast: 13–14% sequential growth (recent pace) from $7.0B → ~$7.9B (~65% YoY); holding 80% YoY would need ~$8.6B. Snowflake's Oct 2026 quarter (+45%) is already reported and covers the same period.
- [ ] One-sentence call: accelerating / stable / decelerating, **on which measure**, and why.
- [ ] What evidence would change the view (e.g., the next disclosure, likely with the funding round in progress).

## 7. Limitations and what paid data would add

- [ ] Few true observations; company figures are floors; run-rate ≠ audited revenue; brief's chart likely third-party.
- [ ] No free job-posting history (current snapshots only, collection started Dec 2026).
- [ ] Assumption that comp relationships transfer to Databricks, and that developer-activity → revenue links hold through the AI shift.
- [ ] Paid data that would help: job-posting panels (history, by function), web-traffic panels, credit-card / cloud-marketplace spend panels, expert calls, cloud-provider marketplace data.

## 8. Presentation reminders

- [ ] Lead with the call; title every exhibit with its finding and number.
- [ ] Mark disclosure dates and major launches on time axes (from `data/ground_truth/events.csv`).
- [ ] Links: repo, dashboard, memo. Check access from a logged-out browser.
- [ ] Keep the case brief and the requesting firm's name out of all materials.

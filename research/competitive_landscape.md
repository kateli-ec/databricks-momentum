# Databricks competitive landscape (as of 2026-12-05)

The company-level data is in `competitive_matrix.csv` (16 rows, with URLs per row). This note puts it in context. "n/a" means I found no public figure. Overlap ratings (High/Medium/Low/None) and lines marked "assessment" are my own judgment from product scope, not sourced facts.

**Databricks baseline.** Revenue run-rate was above $7B in Q2 FY27 (quarter ended Jul 31, 2026), up more than 80% YoY. Within that, Databricks SQL was above $1.5B (growing more than 100%) and Lakebase above $100M ([PR](https://www.databricks.com/company/newsroom/press-releases/databricks-grows-80-yoy-surpasses-7b-revenue-run-rate-scales)). In March 2026 it entered security with Lakewatch, an agentic SIEM in private preview ([PR](https://www.databricks.com/company/newsroom/press-releases/databricks-enters-security-market-launch-lakewatch-new-agentic-siem)). Billing is consumption-based, in DBUs ([pricing](https://www.databricks.com/product/pricing)).

## 1. The landscape in four tiers

**Tier 1: direct platform rivals (high overlap in four or more areas)**
- **Snowflake** is the closest like-for-like rival. Revenue was $4.68B in FY26 ([10-K](https://www.sec.gov/Archives/edgar/data/1640147/000164014726000008/snow-20260131.htm)). Q3 FY27 product revenue was $1.68B, up 45% and accelerating, with NRR of 129% ([8-K](https://www.sec.gov/Archives/edgar/data/0001640147/000164014726000046/fy2027q3earnings.htm), [IT Brief](https://itbrief.com.au/story/snowflake-raises-outlook-as-ai-products-drive-growth)). Snowflake overlaps on warehouse, ETL, AI, governance and agentic BI, and on Postgres through the Crunchy Data deal ([Snowflake](https://snowflake.com/en/news/press-releases/snowflake-acquires-crunchy-data-to-bring-enterprise-ready-postgres-offering-to-the-ai-data-cloud/)). Databricks is growing about twice as fast from a larger base. Snowflake's growth re-accelerated in 2026, so this is not a share-donor story yet.
- **Palantir** overlaps mainly in AI, agents and operational apps. Q3 2026 revenue was $2.31B, up 96%, and US commercial revenue grew 148% ([8-K](https://www.sec.gov/Archives/edgar/data/0001321655/000132165526000045/a2026q3ex991pressrelease.htm)). It sells top-down and is the main rival for "AI agents on enterprise data" budgets. It is not a warehouse rival.
- **Cloudera** and **Teradata** are legacy installed bases that Databricks migrates customers from. Teradata total ARR grew 1% and cloud ARR 11% ([8-K](https://www.sec.gov/Archives/edgar/data/0000816761/000162828026071034/tdc09302026exhibit991.htm)). Cloudera is private and discloses no revenue ([FY26 release](https://www.aap.com.au/aapreleases/globenewswire9651724/)).

**Tier 2: hyperscaler-native (high overlap, plus partnership)**
- **Microsoft Fabric.** Fabric had more than 40,000 paid customers, up 60% or more YoY, as of July 2026 ([transcript](https://www.fool.com/earnings/call-transcripts/2026/08/07/microsoft-msft-q4-2026-earnings-call-transcript/)). Its run-rate passed $2B in January 2026 ([Yahoo](https://finance.yahoo.com/news/microsoft-q2-earnings-call-highlights-010010532.html)). Azure was $33.17B in Q1 FY27, up 48% ([Redmond](https://redmondmag.com/articles/2026/10/30/microsoft-revenue-jumps-as-azure-and-ai-demand--fuel-growth.aspx)). Microsoft is also Databricks' largest channel, because Azure Databricks is a first-party Microsoft service ([Azure](https://azure.microsoft.com/en-us/blog/5-reasons-databricks-runs-best-on-azure/)).
- **Google Cloud (BigQuery).** Google Cloud revenue was $30.7B in Q3 2026, up 103% ([9to5Google](https://9to5google.com/2026/10/28/alphabet-q3-2026-earnings/)). Google says Gemini workflows in BigQuery grew more than 30x YoY ([Google](https://blog.google/company-news/inside-google/message-ceo/alphabet-earnings-q1-2026/)).
- **AWS.** Q3 2026 sales were $46.0B, up 39% ([Amazon](https://aboutamazon.com/news/company-news/amazon-earnings-q3-2026-report)). The relevant services are Redshift, SageMaker, Bedrock, Glue/EMR and Aurora.
- **Oracle.** OCI revenue grew 121% to $7.4B in Q1 FY27 ([Oracle](https://www.oracle.com/news/announcement/q1fy27-earnings-release-2026-09-10/)). Oracle is strongest in OLTP.
- **None of these companies discloses revenue for BigQuery, Redshift, Fabric or Synapse.** Only segment figures exist: Google Cloud, AWS, Azure growth and Fabric customer counts.

**Tier 3: specialists and adjacent players (high overlap in one or two areas)**
- Streaming: **Confluent**, now part of IBM. FY25 revenue was $1.17B, up 21% ([10-K](https://www.sec.gov/Archives/edgar/data/1699838/000169983826000006/cflt-20251231.htm)). IBM closed the acquisition on Mar 17, 2026 ([IBM](https://newsroom.ibm.com/2026-03-17-ibm-completes-acquisition-of-confluent,-making-real-time-data-the-engine-of-enterprise-ai-and-agents)).
- OLTP (the Lakebase overlap): **MongoDB**. Q3 FY27 revenue was $781.7M, up 24%, with Atlas up 29% ([release](https://finviz.com/news/428783/mongodb-inc-announces-third-quarter-fiscal-2027-financial-results)).
- Real-time analytics: **ClickHouse**. The CEO expects ARR above $500M in 2026 ([Dealroom](https://dealroom.co/news/177328-from-salesforce-seller-to-clickhouse-ceo-aaron-katz-on-the-yandex-spinou/)). It was valued at $15B in January 2026 ([TechCrunch](https://techcrunch.com/2026/01/16/snowflake-databricks-challenger-clickhouse-hits-15b-valuation/)).
- Federated SQL: **Starburst**, with ARR above $100M growing about 40% ([Starburst](https://www.starburst.io/press-releases/starburst-crosses-100m-arr-as-enterprises-move-from-bi-to-ai/)). I chose it over Dremio, which SAP acquired in July 2026 ([Yahoo](https://finance.yahoo.com/sectors/technology/articles/sap-acquires-dremio-power-enterprise-134836894.html)).
- Ingestion and transformation: **Fivetran + dbt Labs**, at roughly $600M combined ARR, merged on Jun 1, 2026 ([TechTarget](https://www.techtarget.com/data-technologies/news/366643590/Fivetran-DBT-Labs-complete-merger-to-form-data-layer-for-AI)).
- Security, where Lakewatch overlaps: **Datadog** (Cloud SIEM) and **Elastic** (Elastic Security).

**Tier 4: consumption-software read-across.** Snowflake, MongoDB Atlas, Datadog, Elastic Cloud and (until 2025) Confluent Cloud all recognize revenue on usage. That makes them the best public read-across for the consumption trends behind Databricks' run-rate. One example is Datadog's Q3 2026 sell-off after its largest AI customer cut usage ([ValueAdd](https://valueaddvc.com/pulse/datadog-q3-revenue-1-2b-stock-falls-14pct-ai-customer-2026)).

## 2. Analyst placements (public vendor statements; the Gartner reports themselves are paywalled)

| Report | Date | Placements found in public sources |
|---|---|---|
| Gartner MQ Cloud DBMS 2025 (20 vendors) | Nov 18, 2025 | **Leaders:** Databricks (5th straight year) ([Databricks](https://www.databricks.com/blog/databricks-named-leader-2025-gartner-magic-quadrant-cloud-database-management-systems)); AWS, highest in Ability to Execute ([AWS](https://aws.amazon.com/blogs/database/aws-positioned-highest-in-execution-in-the-latest-gartner-magic-quadrant-for-cloud-database-management-systems)); Google, furthest in vision ([Google](https://cloud.google.com/blog/products/data-analytics/a-leader-in-2025-gartner-magic-quadrant-for-cdbms)); IBM ([IBM](https://www.ibm.com/id-id/new/announcements/ibm-named-a-leader-in-the-2025-gartner-magic-quadrant-for-cloud-database-management-systems)). **Visionary:** Teradata ([Teradata](https://www.teradata.com/Resources/Analyst-Reports/Gartner-Magic-Quadrant-for-Cloud-Database-Management-Systems)). **Unconfirmed:** Snowflake's move to Leader appears only in a personal Substack note ([note](https://substack.com/@sergeycyw/note/c-155218178)). I found no 2025 statement for Microsoft or Oracle; Oracle was a Leader in the 2024 edition ([Oracle](https://www.oracle.com/news/announcement/oracle-named-leader-in-gartner-magic-quadrant-for-cloud-database-management-systems-2025-01-21/)). |
| Gartner MQ Data Science & ML Platforms 2025 | May 28, 2025 | **Leaders:** Google ([Google](https://cloud.google.com/blog/products/ai-machine-learning/gartner-2025-magic-quadrant-for-data-science-and-ml-platforms)), IBM ([IBM](https://www.ibm.com/new/announcements/ibm-named-a-leader-in-the-2025-gartner-magic-quadrant-for-data-science-and-machine-learning-platforms)), AWS ([AWS](https://aws.amazon.com/resources/analyst-reports/gartner/magic-quadrant-for-data-science-and-machine-learning-platforms)), Microsoft ([Azure](https://azure.microsoft.com/en-us/blog/?p=41506)). Databricks was Leader, highest in execution and furthest in vision. This is implied by its 2026 "second consecutive year" claim ([Databricks](https://databricks.com/blog/databricks-positioned-highest-execution-and-furthest-vision-second-consecutive-year-gartner)). |
| Gartner MQ AI Platforms for DSML 2026 (renamed) | Jun 22, 2026 | **Leaders:** Databricks, highest in execution and furthest in vision (same source); Dataiku ([Dataiku](https://www.dataiku.com/ja/blog/dataiku-named-gartner-magic-quadrant-leader-fifth-time)); IBM ([IBM](https://www.ibm.com/forms/mkt-475f1)); DataRobot ([DataRobot](https://www.datarobot.com/resources/2026-gartner-magic-quadrant-for-data-science-and-machine-learning-platforms/)). I found no 2026 statements for Google or Microsoft. |
| Gartner MQ Data Lakehouse Platforms (first edition) | Nov 4, 2026 | **Leaders:** Databricks ([Databricks](https://www.databricks.com/databricks-named-leader-by-gartner)); Snowflake ([Snowflake](https://www.snowflake.com/en/resources/report/snowflake-named-a-leader-in-the-inaugural-2026-gartner-magic-quadrant/)); Google, furthest in vision ([Google](https://cloud.google.com/resources/content/datalakehousemq)). |
| Gartner MQ Cloud Operational DBMS | Nov 12, 2026 | Databricks (Lakebase) is a **Visionary** ([Databricks](https://www.databricks.com/databricks-named-leader-by-gartner)). The three hyperscalers lead the Leaders quadrant ([Virtualization Review](https://virtualizationreview.com/articles/2026/11/16/gartner-cloud-gains-share-but-on-prem-database-spending-keeps-growing.aspx)). |
| IDC MarketScape Worldwide Data Platform Software 2025 | 2025 | Databricks is a Leader ([Databricks](https://www.databricks.com/resources/analyst-research/2025-idc-marketscape-worldwide-data-platforms)). |

## 3. Third-party market-size and share estimates

- **Gartner DBMS market.** It was $140.2B in 2025, up 17.9%; cloud was 67% of spending and on-premises spending grew 7.4% ([Virtualization Review](https://virtualizationreview.com/articles/2026/11/16/gartner-cloud-gains-share-but-on-prem-database-spending-keeps-growing.aspx)). By revenue, the top five since 2022 are AWS, Microsoft, Oracle, Google and IBM. Gartner names Snowflake, Databricks and MongoDB as the emerging vendors taking share ([The Register](https://www.theregister.com/2026/04/21/gartner_bamboozling_dbms_chart_shows/), [Red Gate](https://www.red-gate.com/simple-talk/databases/what-are-the-top-database-platforms-in-2026-a-look-at-the-latest-data/)). **I found no public vendor-level dollar shares;** the 2025 share report is paywalled ([Gartner abstract](https://www.gartner.com/en/documents/7858381)).
- **Synergy Research, cloud infrastructure services in Q3 2026.** The market was $167.7B, up 55%. Shares: Amazon 26%, Microsoft 19%, Google 16% ([TechInsights/Synergy](https://techinsights.com/blog/global-cloud-market-q3-2026-growth), [DCD](https://www.datacenterdynamics.com/en/news/synergy-enterprise-cloud-infrastructure-spending-jumped-55-yoy-in-q3/)). This is useful context for the hyperscaler tier, but it does not measure data platforms.
- **IDC.** I found no public vendor-share figures for cloud data warehouses or data platforms. The only regional figure I found: Asia/Pacific (excluding Japan and China) data-management software grew 10.0% in 2024 ([IDC](https://www.idc.com/resource-center/press-releases/idc-ai-driven-automation-and-cloud-modernization-fuel-15-7-cagr-growth-of-data-management-software-in-asia-pacific-reaching-13-7b-by-2029/)).
- **A rough share I computed myself (not an analyst estimate):** Databricks SQL's run-rate above $1.5B is about 22% of Snowflake's annualized Q3 product revenue (about $6.7B). The figures come from the sources above. These are not like-for-like measures, so treat it as directional only.

## 4. Free alt-data availability: PyPI client downloads

These are from the ClickPy public PyPI dataset (`sql-clickhouse.clickhouse.com`, table `pypi.pypi_downloads_per_month`), Nov 2025 to Oct 2026, retrieved 2026-12-05. Note that the host named in CLAUDE.md, `clickpy-clickhouse`, refused TLS in the probe (`coverage_probe.md`).

| Package (company) | Downloads, last 12 months (M) | History from |
|---|---|---|
| snowflake-connector-python (Snowflake) | 1,868 | 2016-01 |
| google-cloud-bigquery (Google) | 1,807 | 2016-09 |
| pymongo (MongoDB) | 1,066 | 2016-01 |
| databricks-sql-connector (Databricks) | 937 | 2021-08 |
| confluent-kafka (Confluent) | 608 | 2016-05 |
| redshift-connector (AWS) | 608 | 2020-11 |
| elasticsearch (Elastic) | 584 | 2016-01 |
| ddtrace (Datadog) | 427 | 2017-01 |
| clickhouse-connect (ClickHouse) | 274 | 2022-05 |
| oracledb (Oracle) | 260 | 2021-03 |
| teradatasql (Teradata) | 98 | 2018-07 |
| foundry-platform-sdk (Palantir) | 4 | 2024-01 |

## 5. Recommendation: which competitors to zoom in on

**(a) Quantitative signal validation.** The question is whether a free download signal tracks reported revenue at a company where both are observable. Four companies qualify:
1. **Snowflake.** It has the cleanest analog: consumption-recognized product revenue, a high-volume connector with 10 years of history, and fiscal quarters that end Jan/Apr/Jul/Oct like Databricks' ([10-K](https://www.sec.gov/Archives/edgar/data/1640147/000164014726000008/snow-20260131.htm)). It is the first-choice benchmark for databricks-sql-connector.
2. **MongoDB.** Atlas is usage-based and disclosed separately, pymongo has about 1.07B downloads a year, and its quarters end Oct 31, the same alignment as Databricks. It also tests whether the signal works for OLTP, which matters for Lakebase.
3. **Datadog.** It has usage-based subscriptions, ddtrace history from 2017, and strong growth (35%). Its calendar quarters are offset by one month from Databricks', and it has concentration noise from its largest customer.
4. **Elastic.** Its quarters align (Q2 FY27 ended Oct 31, [release](https://finviz.com/news/425525/elastic-reports-second-quarter-fiscal-2027-financial-results)) and history goes back to 2016. Its revenue is mostly subscription, which makes it a useful low-beta control.

**Confluent** is an optional fifth for backtests only: confluent-kafka plus quarterly revenue through Q4 2025, with no reported data after the IBM deal. I excluded Google, AWS and Oracle from validation: their SDKs are heavily used, but their products' revenue is undisclosed.

**(b) Competitive share analysis.**
1. **Snowflake.** It is the head-to-head warehouse and AI-data rival, with public quarterly data. Comparing connector downloads and dbt-snowflake vs dbt-databricks with the revenue ratio gives a direct share read.
2. **Microsoft Fabric.** It is both the biggest distribution threat and the biggest channel (Azure Databricks). Track the Fabric customer counts and run-rate from earnings calls against Azure growth.
3. **Google BigQuery.** It is placed furthest in vision in both the 2025 Cloud DBMS and 2026 Lakehouse MQs, and Google Cloud grew 103%. google-cloud-bigquery downloads give a relative-share proxy, though the BigQuery revenue behind them is undisclosed.
4. **Palantir.** It is the main public rival for enterprise "AI agents on data" budgets, with US commercial revenue up 148%. This lets you check whether Databricks' AI/agent run-rate ($1.7B in June 2026, [CNBC](https://www.cnbc.com/2026/06/16/databricks-revenue-growth-tops-80percent-to-6point9-billion-annualized.html)) is gaining or losing relative share.
5. **ClickHouse.** It is the fastest-growing private challenger (ARR growth above 250% per the company, with a run-rate above $500M expected), now also selling Postgres and LLM observability. clickhouse-connect downloads are a free tracker for it.

If Lakebase or Lakewatch matters for the thesis, add **MongoDB** for the OLTP share question and **Datadog/Elastic** for security.

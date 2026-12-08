# Databricks: investor context notes (as of 2026-12-05)

Every factual claim below has a URL. "Unverified" means only secondary or aggregator sources were found. Databricks is private, so its figures are company-disclosed run-rates (annualized), not audited GAAP revenue. Its fiscal year ends January 31: Q2 FY27 = May to July 2026. ([Series J PR](https://www.databricks.com/company/newsroom/press-releases/databricks-raising-10b-series-j-investment-62b-valuation))

---

## a) What Databricks is

**Scale snapshot**
- Revenue run-rate was above $7B, with growth above 80% YoY in Q2 FY27 (Aug 13, 2026). In the same release: data warehousing (Databricks SQL) run-rate above $1.5B, growing more than 100%; Lakebase above $100M; more than 1,000 customers above $1M run-rate; more than 100 customers above $10M; more than 20,000 organizations, including 70% of the Fortune 500; positive trailing-12-month adjusted free cash flow. ([PR](https://www.databricks.com/company/newsroom/press-releases/databricks-grows-80-yoy-surpasses-7b-revenue-run-rate-scales))
- In February 2026: $5.4B run-rate (above 65% YoY), NRR above 140%, AI products run-rate $1.4B. ([PR](https://databricks.com/company/newsroom/press-releases/databricks-grows-65-yoy-surpasses-5-4-billion-revenue-run-rate)) In June 2026: AI products at $1.7B. ([CNBC](https://www.cnbc.com/2026/06/16/databricks-revenue-growth-tops-80percent-to-6point9-billion-annualized.html))
- Run-rate path: $425M ARR (Feb 2021, [TechCrunch](https://techcrunch.com/2021/02/01/databricks-raises-1b-at-28b-valuation-as-it-reaches-425m-arr/embed/)), $1.5B (Q2 FY24, [TechCrunch](https://techcrunch.com/2023/09/14/databricks-raises-500m-more-boosting-valuation-to-43b-despite-late-stage-gloom)), $3B expected Q4 FY25 ([PR](https://www.databricks.com/company/newsroom/press-releases/databricks-raising-10b-series-j-investment-62b-valuation)), above $4B (Sep 2025, [PR](https://www.databricks.com/company/newsroom/press-releases/databricks-surpasses-4b-revenue-run-rate-exceeding-1b-ai-revenue)), $4.8B (Dec 2025, [PR](https://www.databricks.com/company/newsroom/press-releases/databricks-surpasses-4-8b-revenue-run-rate-growing-55-year-over-year)), $5.4B, $6.9B, then above $7B.
- **Headcount:** no recent official figure. Databricks said about 8,000 employees in March 2025. Third-party trackers for 2026 range from about 10,900 to 17,600, which is unreliable ([summary of trackers incl. Revelio](https://reveliolabs.com/companies/databricks/employees/); [Unify](https://www.unifygtm.com/insights/headcount/databricks)). Wikipedia says about 10,000 (2026) ([Wikipedia](https://en.wikipedia.org/wiki/Databricks)). Treat headcount as unverified, somewhere between about 10k and 16k.
- **Valuation path:** $2.75B (Feb 2019), $6.2B (Oct 2019), $28B (Feb 2021), $38B (Aug 2021), $43B (Sep 2023), $62B (Dec 2024), above $100B (Sep 2025), $134B (Dec 2025 / Feb 2026), $188B (announced Jul 2026), $190B (Aug 2026, $5B led by Coatue). The full list with sources is in `events.csv`. The WSJ reportedly said on Nov 20, 2026 that early talks were under way at about $225B. That report is only available second-hand. ([Let's Data Science](https://letsdatascience.com/news/databricks-reportedly-in-early-talks-to-raise-at-225bn-valua-b097c94f))

**How it charges**
- Billing is by consumption in Databricks Units (DBUs), metered per second. Pay-as-you-go or committed-use discounts, and commitments can be used across clouds. List "from" prices: Data Engineering/Lakeflow $0.15/DBU; Databricks SQL $0.22/DBU; interactive/Apps $0.40/DBU; AI (Model Serving, Vector Search, training) $0.07/DBU; Lakebase $0.069/CU; Genie $0.07/DBU. Storage and networking are billed separately. ([pricing](https://www.databricks.com/product/pricing))
- **Azure Databricks** is a "first-party service sold and supported directly by Microsoft." Microsoft sets prices and bills customers. Customers can pre-purchase DBCUs for 1 or 3 years. ([Azure blog](https://azure.microsoft.com/en-us/blog/5-reasons-databricks-runs-best-on-azure/); [pre-purchase](https://azure.microsoft.com/blog/announcing-azure-databricks-unit-pre-purchase-plan-and-new-regional-availability/))
- **AWS Marketplace** pay-as-you-go has been available since May 2022. Before that it was multi-year contracts only. ([Databricks blog](https://www.databricks.com/blog/2022/05/10/building-a-lakehouse-faster-on-aws-with-databricks-announcing-our-new-pay-as-you-go-offering.html); [listing](https://aws.amazon.com/marketplace/pp/prodview-wtyi5lgtce6n6))
- Pricing actions: launch discounts on serverless GA (July 2024: 50% off jobs/DLT, 30% off notebooks, until Jan 31, 2025) ([blog](https://databricks.com/blog/announcing-general-availability-serverless-compute-notebooks-workflows-and-delta-live-tables)). The Standard tier was retired on AWS/GCP with auto-upgrade to Premium after Oct 1, 2025 ([docs](https://docs.databricks.com/aws/admin/account-settings/standard-tier)). Azure follows from Oct 1, 2026 ([MS docs](https://learn.microsoft.com/azure/databricks/admin/account-settings/standard-tier)). This is effectively a price increase for Standard users. One community estimate puts it at 35% or more, which is unverified. Free Edition launched June 2025 ([PR](https://www.databricks.com/company/newsroom/press-releases/databricks-launches-free-edition-and-announces-100-million)).
- **Revenue split by cloud is not disclosed.** I found no reliable source for the share of revenue that comes through Azure.

**Product lines and free alt-data proxies**

I confirmed every package below exists via the pypi.org / registry.npmjs.org JSON APIs on 2026-12-05. Download counts are pypistats.org / api.npmjs.org last-30-day figures (to 2026-12-04).

| Product line | What it is | Recommended free proxy (verified names) | Last-30d downloads |
|---|---|---|---|
| Platform-wide / developer activity | Workspaces, SDK, CLI, IaC | PyPI `databricks-sdk`; Terraform provider `databricks/databricks` (registry downloads 276.9M cumulative); GitHub `databricks/cli` | 88.8M (sdk) |
| Data Engineering / Lakeflow (Jobs, Pipelines/DLT, Connect) | ETL, orchestration; the core DBU base | PyPI `databricks-connect`, `databricks-bundles` (Declarative Automation Bundles in Python), `dbt-databricks`, `delta-spark`; job postings mentioning "Lakeflow"/"Delta Live Tables" | 5.7M / 1.2M / 4.3M / 24.7M |
| Databricks SQL / warehousing (>$1.5B run-rate) | Serverless SQL warehouses, BI | PyPI `databricks-sql-connector`, `databricks-sqlalchemy`; npm `@databricks/sql`; migration tool PyPI `databricks-labs-lakebridge` (successor to `databricks-labs-remorph`; BladeBridge tech) | 37.7M / n.a. / 3.1M / 8.4k |
| Mosaic AI / Agent Bricks / Model Serving / Vector Search ($1.7B AI run-rate) | GenAI agents, serving, evals | PyPI `databricks-agents`, `databricks-langchain`, `databricks-openai`, `databricks-ai-bridge`, `databricks-vectorsearch`, `databricks-feature-engineering`, `databricks-mcp`; `mlflow-tracing` | 5.2M / 0.54M / – / – / 1.24M / – / – |
| Lakebase (Neon, Mooncake, Electric) (>$100M run-rate) | Serverless Postgres for apps/agents | npm `@databricks/lakebase` (since Feb 2026), `@neondatabase/serverless`, `neonctl`, `@electric-sql/pglite`; PyPI `neon-api`; GitHub `neondatabase/neon` (23.5k stars) | 252k / 34.7M / 2.3M / 183M / 0.19M |
| Unity Catalog (governance) | Catalog, lineage, sharing | PyPI `unitycatalog-client`, `unitycatalog-ai`, `databricks-labs-ucx` (UC migration tool); GitHub `unitycatalog/unitycatalog` (3.6k stars) | 0.72M (client) |
| Open source (Spark, Delta, MLflow) | Top-of-funnel ecosystem | PyPI `pyspark`, `pyspark-client`, `delta-spark`, `deltalake`, `mlflow`, `mlflow-skinny`; GitHub `mlflow/mlflow` (29.1k stars), `delta-io/delta` (9.1k), `apache/spark` (44.7k) | mlflow 24.5M; deltalake 10.9M |
| Databricks Apps | Hosted data/AI apps | npm `@databricks/appkit` (created Dec 2025); GitHub `databricks/appkit`. No PyPI `databricks-apps` package exists (404) | 209k |
| 2026 launches: Genie / Genie Code / Genie One, Lakewatch (SIEM), Lakehouse//RT | Agentic BI, security | No dedicated package found. Use Google Trends ("Databricks Genie"), job-posting keyword counts ("Lakewatch", "Genie"), and Azure/AWS release-notes cadence | n/a |

Proxy caveats:
- CI/CD pipelines inflate PyPI downloads. Use growth rates and ratios, not levels. A useful normalizer is the ratio to Snowflake's `snowflake-connector-python` (105.9M/30d) and `snowflake-snowpark-python` (10.5M).
- `pyspark`, `delta-spark`, `deltalake` and `mlflow` are open source and also used outside Databricks, for example on AWS EMR, Fabric and local setups. They measure the ecosystem, not revenue.
- `@electric-sql/pglite` volume (183M) is mostly embedded/local use unrelated to Databricks billing.
- `neon-api` is maintained by an individual (Kenneth Reitz), so its official status is unverified.
- Job postings are a free proxy for go-to-market and engineering investment: Databricks' careers board, plus job ads from customers that require "Databricks" skills, as a demand proxy.

---

## b) Competitors

| Name | Public/private | Ticker | FYE | Relevant disclosure | Latest growth | Quant comp? |
|---|---|---|---|---|---|---|
| Snowflake | Public | SNOW | Jan 31 | Product revenue (consumption) | Q3 FY27 $1.68B, +45% ([Fool](https://fool.com/investing/2026/12/02/snowflake-stock-surges-on-soaring-sales)) | **Yes.** Same buyer, same consumption model, quarterly product revenue and NRR |
| MongoDB | Public | MDB | Jan 31 | Atlas revenue | Q3 FY27 $605M, +29% ([Constellation](https://www.constellationr.com/insights/news/mongodb-reports-strong-q3-ups-outlook-atlas-demand)) | **Yes.** Consumption DB; Lakebase overlap |
| Datadog | Public | DDOG | Dec 31 | Total revenue (usage-based) | Q3 2026 $1.20B, +35% ([Finviz/BW](https://finviz.com/news/415232/datadog-announces-third-quarter-2026-financial-results)) | **Yes,** as a consumption-software read; not a direct product competitor |
| Elastic | Public | ESTC | Apr 30 | Elastic Cloud revenue | Q2 FY27 $254M, +23% ([Finviz](https://finviz.com/news/425525/elastic-reports-second-quarter-fiscal-2027-financial-results)) | Partial. Smaller and slower; SIEM overlap with Lakewatch |
| Palantir | Public | PLTR | Dec 31 | Total / US commercial | Q3 2026 $2.31B, +96%; US comm. +148% ([SEC 8-K](https://www.sec.gov/Archives/edgar/data/0001321655/000132165526000045/a2026q3ex991pressrelease.htm)) | Partial. Enterprise-AI demand read, but contract-based, not consumption |
| Microsoft (Azure, Fabric) | Public | MSFT | Jun 30 | Azure revenue; Fabric customers | Azure FQ1 FY27 $33.2B, +48% ([LDS](https://letsdatascience.com/news/microsoft-reports-19-revenue-growth-and-48-azure-growth-in-q-bd5ee9a7)); Fabric 40k+ paid, +60% ([MSFT FY26 Q4 transcript](https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/TranscriptFY26Q4.docx)) | No as a valuation comp. Yes as a channel/macro indicator. Partner and competitor at once |
| Google Cloud (BigQuery, Vertex) | Public | GOOGL | Dec 31 | Google Cloud segment (incl. Workspace) | Q3 2026 $30.7B, +103% ([9to5Google](https://9to5google.com/2026/10/28/alphabet-q3-2026-earnings/)) | No. BigQuery not broken out; macro only |
| AWS (Redshift, SageMaker, Bedrock) | Public | AMZN | Dec 31 | AWS segment | Q3 2026 $46B, +39% ([Constellation](https://www.constellationr.com/insights/news/aws-q3-revenue-growth-surges-39-capex-stings-amazons-cash-flow)) | No. Redshift/SageMaker not disclosed; macro/channel only |
| ClickHouse | Private | n/a | n/a | ARR (growth only) | ARR >250% YoY; $15B val. (Jan 2026) ([TechCrunch](https://techcrunch.com/2026/01/16/snowflake-databricks-challenger-clickhouse-hits-15b-valuation/)) | No. Private, sparse data |
| Fivetran + dbt Labs | Private | n/a | n/a | Combined ARR | ~$600M (Oct 2025) ([Fivetran](https://www.fivetran.com/press/fivetran-and-dbt-labs-unite-to-set-the-standard-for-open-data-infrastructure-2025)) | No |
| Confluent | Acquired by IBM (closed Mar 17, 2026, ~$11B) | — | — | — | ([IBM](https://newsroom.ibm.com/2026-03-17-ibm-completes-acquisition-of-confluent,-making-real-time-data-the-engine-of-enterprise-ai-and-agents)) | No. No longer reports |

Snowflake is the only clean quantitative comp. MongoDB and Datadog serve as consumption-software "beta". Hyperscaler cloud growth is the demand backdrop.

---

## c) Competitor and industry state now

**Snowflake (most important comp):** product revenue growth has accelerated for four straight quarters.

| Quarter | Product revenue | YoY | NRR |
|---|---|---|---|
| Q4 FY26 (Jan 2026) | ~$1.23B | +30% | 125% |
| Q1 FY27 (Apr 2026) | $1.33B | +34% | 126% |
| Q2 FY27 (Jul 2026) | $1.49B | +37% | 126% |
| Q3 FY27 (Oct 2026, reported Dec 2, 2026) | $1.68B | +45% | 129% |

Sources: [Q4](https://investors.snowflake.com/news/news-details/2026/Snowflake-Reports-Financial-Results-for-the-Fourth-Quarter-and-Full-Year-of-Fiscal-2026/default.aspx), [Q1](https://investors.snowflake.com/news/news-details/2026/Snowflake-Reports-Financial-Results-for-the-First-Quarter-of-Fiscal-2027/default.aspx), [Q2](https://www.fool.com/investing/2026/09/03/why-snowflake-stock-rocketed-higher-today/), [Q3](https://fool.com/investing/2026/12/02/snowflake-stock-surges-on-soaring-sales).

- **Guidance path:** the FY27 product revenue guide has risen from $5.66B (+27%) to $5.84B to $6.07B, and now $6.232B (+39%). Q4 guide is $1.719–1.724B (+40–41%). ([IT Brief](https://itbrief.com.au/story/snowflake-raises-outlook-as-ai-products-drive-growth); [StockAnalysis](https://stockanalysis.com/news/snow-q3-fy2027-earnings-forecast-raise/))
- **Watch-outs:** adjusted product gross margin fell to 72.6% from 75.9%. That figure comes from StockAnalysis; adjusted EPS figures conflict between sources. Snowflake also signed a $6B five-year AWS commitment and a multi-billion-dollar five-year Azure infrastructure deal ([Yahoo](https://finance.yahoo.com/markets/stocks/articles/snowflake-q1-fiscal-2027-earnings-120043255.html); [Fool](https://fool.com/investing/2026/12/02/snowflake-stock-surges-on-soaring-sales)). AI-driven compute is lifting revenue and compressing margins, the same pattern Databricks describes.
- **Implication:** Databricks (>80%) is still growing roughly twice as fast as Snowflake (+45%), but the gap is narrowing as Snowflake accelerates.

**Other consumption software**
- MongoDB Q3 FY27: Atlas +29% (stable, "seventh consecutive quarter of increasing dollar growth"); Q4 Atlas guide ~+26%; stock fell after hours. ([Constellation](https://www.constellationr.com/insights/news/mongodb-reports-strong-q3-ups-outlook-atlas-demand); [Panabee](https://www.panabee.com/news/mongodb-earnings-q3-2027))
- Datadog Q3 2026: +35%. The Q4 guide implies about 25% growth, a deceleration attributed to lower usage from its largest AI customer. This is a reminder that AI-native customers create concentration and volatility. ([Fool](https://www.fool.com/investing/2026/11/04/why-datadog-stock-took-a-dive-today/); [Zacks via search](https://www.zacks.com/stock/news/3024643/))
- Elastic Q2 FY27: +17% total, cloud +23%. ([Finviz](https://finviz.com/news/425525/elastic-reports-second-quarter-fiscal-2027-financial-results))

**Hyperscaler growth (YoY), last four quarters**

| Calendar qtr | AWS | Azure | Google Cloud |
|---|---|---|---|
| Q4 2025 | +24% ($35.6B) | +39% | +48% ($17.7B; Omdia says 50%) |
| Q1 2026 | +28% ($37.6B) | +40% | +63% (~$20B) |
| Q2 2026 | +37% ($42.2B) | +42–43% (sources differ) | +82% ($24.8B) |
| Q3 2026 | +39% ($46B) | +48% ($33.2B) | +103% ($30.7B, incl. Workspace) |

Sources: [TechCrunch Q4 AWS](https://techcrunch.com/2026/02/05/aws-revenue-continues-to-soar-as-cloud-demand-remains-high), [TechTarget Q4](https://www.techtarget.com/it-infrastructure/news/366638805/GenAI-drives-119B-cloud-revenue-in-Q4), [Fool Q1](https://fool.com/investing/2026/05/12/the-q1-cloud-face-off-is-over-there-was-1-clear-wi/), [Fool Q2](https://www.fool.com/investing/2026/07/28/google-cloud-just-grew-82-heres-why-amazon-and-mic/), [tech-insider Q2 AWS](https://tech-insider.org/google-cloud-82-percent-growth-aws-earnings-2026/), [Redmond Q3 MSFT](https://redmondmag.com/articles/2026/10/30/microsoft-revenue-jumps-as-azure-and-ai-demand--fuel-growth.aspx), [Constellation AWS Q3](https://www.constellationr.com/insights/news/aws-q3-revenue-growth-surges-39-capex-stings-amazons-cash-flow), [9to5Google Q3](https://9to5google.com/2026/10/28/alphabet-q3-2026-earnings/).

- All three hyperscalers accelerated in every quarter. Synergy puts Q3 2026 cloud infrastructure spending at $168B, up 55% ([TelecomTV](https://www.telecomtv.com/content/digital-platforms-services/ai-drives-cloud-services-sector-growth-to-55-in-q3-56566/)). Microsoft guides Azure to +49–50% cc next quarter. Jassy projects AWS growth above 40% in 2027 and 2028 ([CIO Dive](https://www.ciodive.com/news/jassy-sees-aws-hitting-1t-revenue/873369/)).
- **AI capex:** big-four 2026 capex is about $725B, up 77% from about $410B in 2025. Amazon raised its 2026 guide to about $220B. Sell-side models put 2027 above $1T. ([Yahoo Finance](https://finance.yahoo.com/markets/article/magnificent-7-earnings-rush-reveals-ai-spending-surge-with-hyperscaler-capex-set-to-reach-725-billion-in-2026-224901707.html); [Constellation](https://www.constellationr.com/insights/news/aws-q3-revenue-growth-surges-39-capex-stings-amazons-cash-flow)) The data/AI platform layer is being pulled up by this spend.

**Notable competitive moves, 2025–2026**
- **Postgres / OLTP land-grab:** Databricks bought Neon (~$1B, May 2025), Mooncake (Oct 2025) and Electric (Aug 2026) ([Neon PR](https://databricks.com/company/newsroom/press-releases/databricks-agrees-acquire-neon-help-developers-deliver-ai-systems)). Snowflake bought Crunchy Data (~$250M reported, June 2025) ([TechCrunch](https://www.techcrunch.com/2025/06/02/snowflake-to-acquire-database-startup-crunchy-data/); [Nasdaq](https://www.nasdaq.com/articles/snowflakes-smart-250-million-acquisition)). ClickHouse launched Postgres alongside its $400M Series D ([ClickHouse](https://clickhouse.com/fr/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)).
- **Security / SIEM entry:** Lakewatch, plus Antimatter, SiftD.ai and Panther, puts Databricks against Splunk/CrowdStrike ([TNW](https://thenextweb.com/news/databricks-acquires-panther-labs-cybersecurity-ai)).
- **Data-stack consolidation:** Fivetran + dbt merger (closed June 1, 2026) ([Fivetran](https://www.fivetran.com/press/fivetran-dbt-labs-complete-merger-to-create-the-data-infrastructure-for-trusted-ai-agents)). IBM bought Confluent ([IBM](https://newsroom.ibm.com/2026-03-17-ibm-completes-acquisition-of-confluent,-making-real-time-data-the-engine-of-enterprise-ai-and-agents)). Open table formats: Tabular/Iceberg (Jun 2024) and Unity Catalog OSS.
- **Model-vendor deals:** Anthropic (Mar 2025) and OpenAI (Sep 2025), each about $100M ([CNBC](https://www.cnbc.com/2025/09/25/databricks-commits-to-100-million-in-openai-spending-for-ai.html)). SAP resells Databricks (Feb 2025) ([PR](https://www.databricks.com/de/company/newsroom/press-releases/databricks-announces-launch-sap-databricks)).
- **Pricing war: no evidence found.** I found no reports of list-price cuts between Databricks and Snowflake in 2025–26. One contract dataset (SpendHound, 160 contracts) shows Databricks enterprise prices up about 0.6% YoY ([SpendHound](https://www.spendhound.com/marketplace/databricks-pricing)). The Standard-tier retirement is a mix-shift price increase.

---

## d) Key investor debates and risks

1. **IPO timing.** Ghodsi said on June 4, 2026 that "We will be a public company. I just think this is a terrible year to go public," citing SpaceX/OpenAI/Anthropic mega-IPOs ([Bloomberg Law](https://news.bloomberglaw.com/capital-markets/databricks-ceo-plans-to-avoid-ipo-during-year-of-huge-offerings)). 2027 is the earliest per secondary reports. There is no public S-1 and no confirmed confidential filing ([Morningstar](https://www.morningstar.com.au/stocks/ahead-an-ipo-maths-behind-databricks-190-billion-valuation-doesnt-add-up)). Repeated private rounds and debt ($1.8B in Jan 2026; ~$2B in Feb 2026) reduce the urgency ([CNBC](https://www.cnbc.com/2026/01/23/databricks-obtains-1point8-billion-in-additional-debt-ahead-of-ipo.html)).
2. **Valuation.** $190B on a run-rate above $7B is about 27x. The reported ~$225B talks imply about 32x ([TFN calc via search](https://techfundingnews.com/?p=74259)). Morningstar argues the math "doesn't add up" ([Morningstar](https://www.morningstar.com.au/stocks/ahead-an-ipo-maths-behind-databricks-190-billion-valuation-doesnt-add-up)). For comparison, Snowflake grows about 45%, so Databricks' premium depends on sustaining roughly 2x Snowflake's growth.
3. **Gross margin and AI revenue quality.** Ghodsi said margin "will go lower" because agents generate far more queries ([CNBC](https://www.cnbc.com/2026/06/16/databricks-revenue-growth-tops-80percent-to-6point9-billion-annualized.html)). Subscription gross margin was above 80% in FY25, per CNBC. Snowflake's margin is compressing too. Run-rate figures are management-defined, selectively timed with fundraises, and unaudited.
4. **AI revenue durability and concentration.** The AI run-rate grew from $1B (Sep 2025) to $1.7B (Jun 2026). How much is experimentation versus production is unknown. Datadog's largest-AI-customer wobble shows the risk of AI-native customer concentration ([Fool](https://www.fool.com/investing/2026/11/04/why-datadog-stock-took-a-dive-today/)).
5. **Microsoft/Azure dependence.** Azure Databricks is sold and billed by Microsoft ([Azure](https://azure.microsoft.com/en-us/blog/5-reasons-databricks-runs-best-on-azure/)), while Microsoft pushes Fabric (40k+ paid customers, +60%). The partnership was extended "into the 2030s" in July 2026 ([Microsoft](https://news.microsoft.com/source/2026/07/23/databricks-and-microsoft-expand-partnership-to-help-enterprises-bring-business-context-to-enterprise-ai/)), which reduces near-term channel risk. Snowflake also signed a large Azure deal. The Azure revenue share is undisclosed, which is a key diligence gap.
6. **Competition and scope creep.** The company is expanding into OLTP (Lakebase), SIEM (Lakewatch), BI/agents (Genie) and apps. That broadens the TAM but adds integration risk across roughly 10 tuck-ins in 2025–26. Snowflake re-accelerating and hyperscaler-native tools (BigQuery, Fabric, Redshift) are the main threats.

---

## Recommended alt-data proxies (summary)
- **Core consumption (Data Eng + SQL):** `databricks-sdk`, `databricks-sql-connector`, `databricks-connect` PyPI downloads; Terraform provider `databricks/databricks` downloads. Benchmark against `snowflake-connector-python` / `snowflake-snowpark-python` / Terraform `snowflakedb/snowflake`.
- **Warehousing share gain:** `databricks-sql-connector` vs `snowflake-connector-python` ratio; `@databricks/sql` vs `snowflake-sdk` (npm); `dbt-databricks` vs `dbt-snowflake` adapter downloads (I did not check `dbt-snowflake`; verify before use).
- **AI / Agent Bricks:** `databricks-agents`, `databricks-langchain`, `databricks-openai`, `databricks-vectorsearch`, `mlflow-tracing`.
- **Lakebase:** `@databricks/lakebase`, `@neondatabase/serverless`, `neonctl` (npm).
- **Governance / ecosystem:** `unitycatalog-client`, `databricks-labs-ucx`; GitHub stars on `unitycatalog/unitycatalog`, `mlflow/mlflow`, `delta-io/delta`.
- **Apps:** `@databricks/appkit` (npm).
- **Genie / Lakewatch / brand demand:** Google Trends and job-posting keyword counts (no package proxy exists).

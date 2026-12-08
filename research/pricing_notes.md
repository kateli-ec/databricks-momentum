# Databricks pricing: current product lines and tier history (as of 2026-12-05)

Companion files: `pricing_current.csv` (current list prices by SKU) and `pricing_history.csv` (per-DBU list prices by capture date, cloud and tier, each with the exact Wayback or live URL it came from).

**How the numbers were collected.** The databricks.com pricing pages now load their prices with JavaScript, so the page HTML shows "Loading...". The prices are served from one JSON file, https://www.databricks.com/en-pricing-assets/data/pricing/cards.json, organised as plan → cloud → SKU → region. Before Sept 2025 the same file lived at `/en-website-assets/data/pricing/cards.json`. Unless stated otherwise, prices below are list prices for these regions: AWS US East (N. Virginia), Azure US East, GCP US (Iowa). The Wayback Machine has archived copies of this JSON file from 2024-07 onward. For 2020–2023, prices come from archived static HTML pages (aws-pricing, azure-pricing, gcp-pricing).

---

## (a) Product lines as Databricks groups them today vs our earlier mapping

The landing page https://www.databricks.com/product/pricing (fetched 2026-12-05) shows seven product-line cards. The left-hand navigation on the sub-pages (e.g. https://www.databricks.com/product/pricing/lakeflow-jobs) adds Collaboration as its own group, plus Beta Products and Calculators.

| # | Product line (as shown) | Sub-products listed | "Starting at" (landing page) |
|---|---|---|---|
| 1 | **Data Engineering** | Lakeflow Jobs, Lakeflow Pipelines, Lakeflow Connect | $0.15 / DBU |
| 2 | **Data Warehousing** | Databricks SQL (Classic, Pro, Serverless) + Lakehouse RT (served at /product/pricing/databricks-lakehouse; /databricks-sql 301-redirects there) | $0.22 / DBU |
| 3 | **Interactive workloads** | Compute for Data Science (all-purpose/serverless notebooks), Databricks Apps | $0.40 / DBU |
| 4 | **Operational Database** | Lakebase (managed Postgres) | $0.069 / CU |
| 5 | **Artificial Intelligence** | Unity Gateway (AI Gateway), Agent Bricks, AI Functions, Model Serving, Foundation Model Serving, Proprietary Foundation Model Serving, AI Search (formerly Vector Search), Agent Evaluation, Model Training, AI Runtime | $0.07 / DBU |
| 6 | **Genie** | Genie One (enterprise knowledge), Genie Agents (NL Q&A), Genie Code (AI coding assistant) | $0.07 / DBU "beyond free usage" |
| 7 | **Platform** | Tiers and Add-ons, Managed Services, Data Transfer and Connectivity, Storage, Delta Share from SAP BDC, Collaboration (Clean Rooms, View Sharing) | no price shown |

Source for all of the above: https://www.databricks.com/product/pricing. The navigation tree is in https://www.databricks.com/en-pricing-assets/page-data/product/pricing/lakeflow-jobs/page-data.json.

**Notes on the landing-page "starting at" prices.** These are the lowest prices across all clouds and tiers:
- $0.15 = AWS/GCP Premium Jobs Classic.
- $0.40 = the legacy **Azure Standard** All-Purpose rate. Premium All-Purpose is $0.55 on every cloud.
- $0.069 = Lakebase Always-On, AWS/GCP Premium, per CU-hour.

Source: cards.json (link above).

**How this differs from our earlier mapping** ("Data engineering / Lakeflow; Data warehousing (Databricks SQL); AI (Mosaic AI, Agent Bricks, model serving); Lakebase; Unity Catalog; Open source"):
1. **Interactive workloads is its own line.** It covers all-purpose clusters, serverless notebooks and Databricks Apps. Our mapping had no home for it, even though all-purpose compute is one of the largest classic DBU SKUs.
2. **Genie is a separate line, not part of AI.** Pricing: Genie One and Genie Agents free until Jan 31 2027; Genie Code 25% off until then; 150 free DBUs per user per month. Source: https://www.databricks.com/product/pricing/genie.
3. **"Mosaic AI" no longer appears as a product-line name.** The line is called "Artificial Intelligence". "Mosaic" survives only as an internal key in the price data (`Mosaic` = model training reservations).
4. **Unity Catalog is not priced as a product line.** Governance appears as features of the Premium/Enterprise tiers on https://www.databricks.com/product/pricing/platform-addons. Unity Catalog cross-workspace governance, lineage and Managed Delta Sharing are included in Premium and Enterprise. The add-on SKUs sit under Platform › Managed Services: Data Quality Monitoring, Predictive Optimization, FGAC, Data Classification, Managed DR. Source: https://www.databricks.com/product/pricing/managed-services. The "AI Gateway" is now branded **Unity Gateway**. Source: https://www.databricks.com/product/pricing/ai-gateway.
5. **"Open source" has no pricing line.** It appears only as a site-navigation item ("Open Source Technologies") on https://www.databricks.com/product/pricing.
6. **Lakebase is shown as "Operational Database".** It is the only line priced in **CU** (capacity units) rather than DBU. Source: https://www.databricks.com/product/pricing/lakebase.
7. **Platform and Collaboration lines are missing from our mapping.** They cover storage ($/DSU), data transfer, Clean Rooms ($50 per collaborator per day), View Sharing, the SAP BDC share, and security add-ons charged as a % of spend.

**DBU definition.** "A Databricks Unit (DBU) is a normalized unit of processing power on the Databricks Lakehouse Platform used for measurement and pricing purposes. The number of DBUs a workload consumes is driven by processing metrics, which may include the compute resources used and the amount of data processed." Source: https://www.databricks.com/product/pricing (FAQ).

The 2020 definition was "a unit of processing capability per hour, billed on per-second usage … 1 DBU is the equivalent of Databricks running on a c4.2xlarge machine for an hour." Source: http://web.archive.org/web/20200408140747id_/https://databricks.com/product/aws-pricing. The same pricing page also defines the DSU (Databricks Storage Unit).

**Current plan tiers.** AWS and GCP offer **Premium** and **Enterprise**. Azure offers **Premium**, and still has a legacy Standard tier until Oct 1 2026. The pages state: "The Premium tier on Azure Databricks corresponds to the Enterprise tier on AWS and GCP." Source: https://www.databricks.com/product/pricing/lakeflow-jobs.

What **Enterprise adds** over Premium on AWS (https://www.databricks.com/product/pricing/platform-addons):
- IP Access List (included in Premium on GCP), Customer Managed Keys, PrivateLink.
- Access to the Enhanced Security & Compliance add-on (Compliance Security Profile, Enhanced Security Monitoring, Automatic Cluster Update). On AWS/GCP this costs 15% of product spend before discounts; on Azure Premium it costs 10%.
- The Mission Critical add-on (Managed Disaster Recovery + ESC): 30% of product spend, shown with a promotion of 15% ("save 50% until June 30, 2027").

Enterprise also carries higher DBU rates on most SKUs:

| SKU (AWS) | Premium | Enterprise |
|---|---|---|
| Jobs Classic | $0.15 | $0.20 |
| All-Purpose | $0.55 | $0.65 |
| Jobs/Pipelines Serverless | $0.35 | $0.45 |
| Interactive Serverless | $0.75 | $0.95 |
| Apps | $0.75 | $0.95 |
| Lakebase autoscaling (per CU-hour) | $0.092 | $0.111 |

SQL, classic DLT, Model Serving and FM APIs cost the same on both tiers. Source: cards.json.

On GCP, a banner reads: "Limited time promotion - products on the GCP Enterprise tier offered at the same price as on the GCP Premium tier until June 30, 2026" (https://www.databricks.com/product/pricing/lakeflow-jobs). That banner was still displayed on 2026-12-05 even though the date has passed. GCP Enterprise first appears in the price data in the 2025-11-03 capture (http://web.archive.org/web/20251103033126id_/https://www.databricks.com/en-pricing-assets/data/pricing/cards.json). It is absent from the 2025-03-27 capture (http://web.archive.org/web/20250327002816id_/https://www.databricks.com/en-website-assets/data/pricing/cards.json).

**Committed-use discounts are mentioned on the landing page.** "Databricks offers you opportunities to access discounts and other benefits when you commit to certain levels of usage. The larger your usage commitments, the greater your benefits, including options to flexibly use commitments across multiple clouds." Each product page says "Pay as you go with a 14-day free trial or contact us for committed-use discounts". Sources: https://www.databricks.com/product/pricing, https://www.databricks.com/product/pricing/lakeflow-jobs.

---

## (b) Tier history (Standard / Premium / Enterprise)

Compact table, $/DBU list price, pay-as-you-go (S = Standard, P = Premium, E = Enterprise):

| Compute type | AWS Apr-2020 (S/P/E) | AWS May-2022 (S/P/E) | AWS Jul-2024 (S/P/E) | AWS Dec-2026 (P/E) | Azure 2020→2026 (S/P) | GCP Nov-2021 (S/P) | GCP Dec-2026 (P/E) |
|---|---|---|---|---|---|---|---|
| Jobs Light | 0.07 / 0.10 / 0.13 | 0.07 / 0.10 / 0.13 | – (still 0.10/0.13 P/E in Mar-2025 calculator data) | – | 0.07 / 0.22 | – | – |
| Jobs Compute (classic, incl. Photon from late 2022) | 0.15 / 0.20 / 0.25 | 0.10 / 0.15 / 0.20 | 0.10 / 0.15 / 0.20 | 0.15 / 0.20 | 0.15 / 0.30 (unchanged) | 0.15 / 0.22 | 0.15 / 0.20 |
| All-Purpose (incl. Photon) | 0.40 / 0.55 / 0.65 | 0.40 / 0.55 / 0.65 | 0.40 / 0.55 / 0.65 | 0.55 / 0.65 | 0.40 / 0.55 (unchanged) | 0.40 / 0.55 | 0.55 / 0.65 |
| DLT Core / Pro / Advanced | n/a | 0.20–0.36 on all tiers | S, P and E all 0.20 / 0.25 / 0.36 | 0.20 / 0.25 / 0.36 on P and E | Premium only: 0.30 / 0.38 / 0.54 | DLT Adv 0.40 (S & P, May-2022) | 0.20 / 0.25 / 0.36 |
| SQL Classic / Pro / Serverless | n/a | Premium/Enterprise only: 0.22 (SQL Compute); Serverless 0.70 | Premium/Enterprise only: 0.22 / 0.55 / 0.70 | 0.22 / 0.55 / 0.70 (P = E) | Premium only: 0.22 / 0.55 / 0.70 | Premium only 0.22 | 0.22 / 0.55 / 0.70 |
| Serverless Jobs / Pipelines | n/a | n/a | P 0.35, E 0.45 | P 0.35, E 0.45 | Premium only 0.45 | n/a | P 0.35, E 0.45 |
| Model Serving (CPU) | n/a | n/a | 0.07 (P & E) | 0.07 | Premium only 0.07 | n/a | 0.07 |

Sources by column:
- AWS 2020: http://web.archive.org/web/20200408140747id_/https://databricks.com/product/aws-pricing
- AWS 2022: http://web.archive.org/web/20220523200648id_/https://databricks.com/product/aws-pricing
- AWS 2024 Standard: http://web.archive.org/web/20240716210727id_/https://www.databricks.com/en-website-assets/data/pricing/AWS.json
- AWS 2024 Premium/Enterprise: http://web.archive.org/web/20240725130024id_/https://www.databricks.com/en-website-assets/data/pricing/cards.json
- 2026 (AWS and GCP): https://www.databricks.com/en-pricing-assets/data/pricing/cards.json
- Azure 2020: http://web.archive.org/web/20200422213243id_/https://databricks.com/product/azure-pricing
- Azure 2026: the Azure Retail Prices API, https://prices.azure.com/api/retail/prices?$filter=serviceName eq 'Azure Databricks' and armRegionName eq 'eastus'. It lists Standard Jobs $0.15 (effective since 2019-03-01) and Premium Jobs $0.30 (effective since 2019-03-01).
- GCP 2021: http://web.archive.org/web/20211106051449id_/https://databricks.com/product/gcp-pricing

**Narrative of price changes:**
- **Classic DBU rates have been very stable.** All-Purpose ($0.40 / $0.55 / $0.65) has not changed on AWS from 2020 to today. On Azure, Standard and Premium rates (Jobs $0.15/$0.30, All-Purpose $0.40/$0.55, Jobs Light $0.07/$0.22) are identical in Apr-2020 and in today's Azure retail price list. Sources are in pricing_history.csv.
- **AWS cut its Jobs Compute price in 2020.** It fell by $0.05/DBU on every tier: Standard 0.15→0.10, Premium 0.20→0.15, Enterprise 0.25→0.20. The cut happened between the 2020-04-08 capture (http://web.archive.org/web/20200408140747id_/https://databricks.com/product/aws-pricing) and the 2020-09-28 capture (http://web.archive.org/web/20200928094437id_/https://databricks.com/product/aws-pricing). The exact date was not pinned down.
- **GCP Premium Jobs Compute fell from $0.22 to $0.15.** The 2021–2022 rate was $0.22 (http://web.archive.org/web/20221127122510id_/https://databricks.com/product/gcp-pricing). By 2024-07 it was $0.15 (http://web.archive.org/web/20240725130024id_/https://www.databricks.com/en-website-assets/data/pricing/cards.json). The 2023 GCP pages load prices with JavaScript, so the exact date of the change could not be pinned down.
- **SQL pricing:**
  - SQL Compute (preview) was $0.15/DBU on AWS Premium and Enterprise in May 2021 (http://web.archive.org/web/20210506133931id_/https://databricks.com/product/aws-pricing).
  - By May 2022 it was $0.22 (http://web.archive.org/web/20220523200648id_/https://databricks.com/product/aws-pricing).
  - Serverless SQL launched at $0.70/DBU with the note "Price effective from June 1st, 2022. Until then a discounted price of $0.55/DBU is applicable" (same capture).
  - SQL Pro at $0.55 appears by 2024. Azure meter "Premium SQL Compute Pro" has an effective date of 2024-02-01 (Azure Retail Prices API).
  - No SQL SKU has ever been available on the Standard tier. All captures show "-" for Standard.
- **Photon.** From late 2022, "Jobs Compute Photon" and "All-Purpose Compute Photon" appear as separate SKUs at the **same $/DBU** as the non-Photon SKUs:
  - AWS: http://web.archive.org/web/20221203144912id_/https://databricks.com/product/aws-pricing
  - Azure: the Photon meters have an effective date of 2022-11-01 (Azure Retail Prices API).
  - The DBU/hour multiplier for Photon instances is **not** shown on these pages (see gaps).
- **Serverless compute.** Serverless for notebooks, jobs and DLT went GA on 2024-07-15 with "an introductory promotional discount … until January 31, 2025 … 50% price reduction on serverless compute for Workflows and SDP and a 30% price reduction for Notebooks". Source: https://www.databricks.com/blog/announcing-general-availability-serverless-compute-notebooks-workflows-and-delta-live-tables. List prices have stayed at Premium $0.35 / Enterprise $0.45 (jobs and pipelines) and $0.75 / $0.95 (notebooks) on AWS from 2024-07 to 2026-12 (cards.json captures in pricing_history.csv).
- **Databricks Apps.** The rate was $0.375 (AWS Premium) and $0.475 (AWS Enterprise) in the 2024-11 to 2025-03 captures (http://web.archive.org/web/20241114162534id_/https://www.databricks.com/en-website-assets/data/pricing/cards.json). By 2025-11 it was $0.75 / $0.95 (http://web.archive.org/web/20251103033126id_/https://www.databricks.com/en-pricing-assets/data/pricing/cards.json). This is a 2x change in the listed number; the unit or DBU definition may also have changed (not verified).
- **Promotions live on 2026-12-05:**
  - Lakebase Compute: 50% off until Jan 31 2027 (https://www.databricks.com/product/pricing/lakebase). The Azure meter "Premium Database Serverless Compute" is $0.26 effective 2026-12-01 vs the $0.52 list price (Azure Retail Prices API).
  - Lakehouse RT: 30% off until Jan 31 2027 (https://www.databricks.com/product/pricing/databricks-lakehouse).
  - Data Quality Monitoring: 50% off until Jan 31 2027 (https://www.databricks.com/product/pricing/managed-services).
  - Genie: free or discounted until Jan 31 2027 (https://www.databricks.com/product/pricing/genie).
  - Lakeflow Connect: free tier of 100 DBUs per workspace per day (https://www.databricks.com/product/pricing/lakeflow-connect).
- **Tier availability.** All tiers were published self-serve, pay-as-you-go list prices; they were not reserved for enterprise contracts. The exceptions were in 2020: HIPAA and Customer Success Engineers under Enterprise were "Subject to a minimum dollar commitment", and a separate "Dedicated / Custom Pricing" tier was sold by contact only (http://web.archive.org/web/20200408140747id_/https://databricks.com/product/aws-pricing). Azure and GCP historically had only Standard and Premium (Azure: http://web.archive.org/web/20220410153224id_/https://databricks.com/product/azure-pricing; GCP: http://web.archive.org/web/20211106051449id_/https://databricks.com/product/gcp-pricing).

---

## (c) Standard tier retirement and implied price increase

- **AWS.** "Customers have until October 1, 2025, to upgrade existing workspaces to the Premium or Enterprise tier. Any remaining Standard tier workspaces on October 1, 2025, will be automatically upgraded to the Premium tier … Starting immediately, all new subscriptions must be created on the Premium or Enterprise tier. Existing Standard tier customers can continue to create new Standard workspaces until Oct 1, 2024." The page was last updated May 3, 2024, which is when the change was announced. Sources: http://web.archive.org/web/20250418011725id_/https://docs.databricks.com/aws/en/admin/account-settings/standard-tier and http://web.archive.org/web/20251207025017id_/https://docs.databricks.com/aws/en/admin/account-settings/standard-tier. The live AWS docs page now returns 404.
  - AWS Standard prices were still in the calculator data on 2024-07-16 (http://web.archive.org/web/20240716210727id_/https://www.databricks.com/en-website-assets/data/pricing/AWS.json). They were gone by 2025-03-17 (http://web.archive.org/web/20250317122201id_/https://www.databricks.com/en-website-assets/data/pricing/AWS.json).
- **GCP.** "After October 1, 2025, all Standard tier workspaces were automatically upgraded to the Premium tier." Source: https://docs.databricks.com/gcp/en/admin/account-settings/standard-tier.
- **Azure.** "Starting October 1, 2026, any remaining Standard tier workspaces will be automatically upgraded to the Premium tier through a phased rollout … Starting April 1, 2026, all new workspaces must be created on the Premium tier." Source: https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/standard-tier (updated 2026-11-12). The Azure pricing page says: "Azure Databricks standard tier will be retired on October 1, 2026. New standard tier workspace creation will not be supported after April 1, 2026" (https://azure.microsoft.com/en-us/pricing/details/databricks/).
- **Carve-out for Jobs Compute in upgraded workspaces.** Current Databricks pricing FAQ: "For existing Standard tier workspaces, Jobs Compute and Jobs Compute Photon are priced at $0.10/DBU on AWS and GCP, and $0.15/DBU on Azure." Source: https://www.databricks.com/product/pricing/lakeflow-jobs. This suggests that former Standard workspaces keep their old Jobs rate after the upgrade, but the FAQ wording is ambiguous.
- **What Standard customers gain on Premium:** Unity Catalog, SQL, Mosaic/AI, Lakeflow pipelines, serverless, Lakebase, Genie Code, managed services, and advanced security. Source: https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/standard-tier.

**Implied list-price increase, Standard → Premium (per DBU):**

| Compute type | AWS | Azure | GCP |
|---|---|---|---|
| Jobs Compute | 0.10 → 0.15 = +50%, but the carve-out above keeps $0.10 for existing Standard workspaces | 0.15 → 0.30 = +100%, but the carve-out keeps $0.15 | 0.15 → 0.22 = +47% (2021–22 prices); $0.10 Standard (FAQ) → $0.15 Premium today = +50%, minus the carve-out |
| All-Purpose | 0.40 → 0.55 = +37.5% | 0.40 → 0.55 = +37.5% | 0.40 → 0.55 = +37.5% |
| Jobs Light | 0.07 → 0.10 = +43% | 0.07 → 0.22 = +214% | n/a |
| DLT | 0.20 / 0.25 / 0.36 on both tiers: no change | Standard had no DLT | Advanced 0.40 on both tiers (2022) |

Sources:
- AWS: http://web.archive.org/web/20240716210727id_/https://www.databricks.com/en-website-assets/data/pricing/AWS.json
- Azure: https://prices.azure.com/api/retail/prices?$filter=serviceName eq 'Azure Databricks' and armRegionName eq 'eastus'
- GCP 2021–22: http://web.archive.org/web/20221127122510id_/https://databricks.com/product/gcp-pricing
- GCP today and the carve-out: https://www.databricks.com/product/pricing/lakeflow-jobs

With the Jobs carve-out, the main forced price increase for upgraded Standard customers is on **All-Purpose (interactive) compute: +37.5% on every cloud**. On Azure, Jobs Light also rises sharply, from $0.07 to $0.22.

---

## (d) Pay-as-you-go vs committed-use / enterprise contracts

- **Published prices are pay-as-you-go list prices.** The landing page defines "List Price - The Price List displays Databricks' undiscounted price for each SKU". Promotional discounts may or may not stack with committed-use discounts; Databricks "will publish or communicate additional details (such as … whether a Promotional Discount cumulates with Committed Use Contract discounts)". Pay-as-you-go accounts on AWS and GCP are billed monthly by credit card, and invoice or annual plans are available on request. Source: https://www.databricks.com/product/pricing.
- **Committed Use Contracts.** "The larger your usage commitments, the greater your benefits, including options to flexibly use commitments across multiple clouds." The discount levels are not published; customers are told to contact sales. Source: https://www.databricks.com/product/pricing. Pricing pages have mentioned "discounted usage commitment pricing options" since at least 2020 (http://web.archive.org/web/20200928094437id_/https://databricks.com/product/aws-pricing).
- **Azure.** Microsoft bills Azure Databricks and sets its price ("Pricing for Azure Databricks is set by Microsoft", https://www.databricks.com/product/pricing). Customers can pre-purchase **Databricks Commit Units (DBCU)** for 1 or 3 years, with "up to 37% savings over pay-as-you-go DBU prices". DBCUs draw down across all workloads and tiers at the list DBU price (https://azure.microsoft.com/en-us/pricing/details/databricks/). Published DBCU price points from https://prices.azure.com/api/retail/prices?$filter=serviceName eq 'Azure Databricks' and priceType eq 'Reservation' (discount = 1 − price/DBCU):
  - **1-year:**

    | DBCUs | Price | Discount |
    |---|---|---|
    | 12,500 | $12,000 | 4% |
    | 25,000 | $23,500 | 6% |
    | 50,000 | $46,000 | 8% |
    | 100,000 | $89,000 | 11% |
    | 200,000 | $172,000 | 14% |
    | 350,000 | $287,000 | 18% |
    | 500,000 | $400,000 | 20% |
    | 750,000 | $577,500 | 23% |
    | 1,000,000 | $730,000 | 27% |
    | 1,500,000 | $1,050,000 | 30% |
    | 2,000,000 | $1,340,000 | 33% |

  - **3-year:**

    | DBCUs | Price | Discount |
    |---|---|---|
    | 37,500 | $35,250 | 6% |
    | 75,000 | $69,000 | 8% |
    | 150,000 | $135,000 | 10% |
    | 300,000 | $261,000 | 13% |
    | 600,000 | $504,000 | 16% |
    | 1,050,000 | $819,000 | 22% |
    | 1,500,000 | $1,140,000 | 24% |
    | 2,250,000 | $1,642,500 | 27% |
    | 3,000,000 | $2,070,000 | 31% |
    | 4,500,000 | $2,970,000 | 34% |
    | 6,000,000 | $3,780,000 | 37% |

  - Most tiers have been effective since 2019-07-08. The 12,500 (1-year) and 37,500 (3-year) tiers were added 2023-09-01.
- **Tiers vs contracts.** Premium and Enterprise are workspace or account plan levels with published PAYG rates, and anyone can buy them self-serve. Committed-use contracts are a separate discount layer applied on top of the tier list price. Historically, only "Dedicated / Custom Pricing" (2020) and some Enterprise features (HIPAA, CSEs) required a minimum commitment (http://web.archive.org/web/20200408140747id_/https://databricks.com/product/aws-pricing).

---

## (e) Gaps and caveats

1. **AWS Standard 2022–2024 rows come from the calculator data, not page text.** No Wayback capture of a static AWS page with Standard prices exists after early 2023; the archived pages (e.g. 2023-08) load prices with JavaScript. The 2024 AWS Standard figures come from the archived calculator data AWS.json (2024-07-16).
2. **GCP pricing for 2023 to mid-2024 is missing.** The GCP Premium Jobs cut from $0.22 to $0.15, and the change in GCP Standard Jobs from $0.15 to $0.10 (the FAQ figure), are not dated. No archived GCP price JSON exists before 2026-06.
3. **The exact date of the AWS 2020 Jobs Compute cut is unknown.** It falls between April and September 2020.
4. **Photon's DBU-per-hour multiplier is not covered.** It lives in the instance-type calculator, which was not extracted. Only the $/DBU rate (the same as non-Photon) is recorded.
5. **The Databricks Apps change from $0.375 to $0.75 may be a unit change** rather than a price increase. Not verified.
6. **Negotiated commit discounts on AWS and GCP are not published.** Only the Azure DBCU schedule is public.
7. **cards.json is the data behind the visible page.** Prices in pricing_current.csv were read from it for one region per cloud; other regions differ (e.g. Jakarta, GovCloud and SAP SKUs are higher). Some cards show "X" (beta products) or None (per-model pricing such as Foundation Model and Proprietary model serving). Per-model token prices were not extracted.
8. **The Azure Retail Prices API is live data, not an archived snapshot.** Its `effectiveStartDate` fields support the claim that Azure Standard and Premium classic rates have not changed since 2018–2019.
9. **The overview page's Data Engineering $0.15 doesn't name a cloud or tier.** It matches both AWS/GCP Premium Jobs and Azure Standard Jobs.

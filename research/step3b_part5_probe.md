# Step 3b Part 5: probe of new-customer sources

Probe date: 2026-12-06. Rule from research/step3b_customer_plan.md Part 5: a source is collected only
if it has (1) free history back to at least 2021, (2) coverage of Databricks and at least three of
Snowflake, MongoDB, Datadog, Elastic and Confluent, and (3) no login.

| Source | History to 2021 | Databricks + 3 peers | No login | Result |
|---|---|---|---|---|
| 1. Credly certification badges | No | No | Yes | Fail, not collected |
| 2. Customer-story pages (Wayback first capture) | Yes | Yes (all six) | Yes | Pass, collected |
| 3. Databricks Asset Bundles on GitHub | No (product from 2023) | Databricks only by design | Yes (free token) | Collected as the Databricks-only exhibit the plan anticipates; fails the 2021 test strictly |

## 1. Credly certification badges

**Approach.** Located each vendor's Credly organisation page, checked whether public pages expose
issued or earner counts, counted Wayback snapshots per year (CDX API, status 200), and read
Credly's website terms.

**Findings.**
- Databricks does not issue its certifications through Credly. Its credentials are on
  credentials.databricks.com (Accredible). `credly.com/organizations/databricks` and
  `credly.com/org/databricks` have no captures; the live page returns 404. Elastic and Confluent
  also have no captures under those slugs.
- Wayback captures of the organisation badge pages (status 200, by year):

  | Vendor | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
  |---|---|---|---|---|---|---|---|
  | Databricks | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | Snowflake | 0 | 1 | 3 | 4 | 0 | 0 | 0 |
  | MongoDB | 0 | 0 | 2 | 1 | 4 | 3 | 4 |
  | Datadog | 0 | 0 | 1 | 5 | 2 | 3 | 2 |
  | Elastic | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
  | Confluent | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- The pages do not show how many badges were issued. An archived Datadog organisation page
  (2023-09-21) embeds badge-template JSON whose only count is `total_count: 10`, the number of
  templates. An archived badge-template page (Datadog Fundamentals, 2025-07-14) has no earner or
  issued count either. Earner directories are off (`has_earner_directory: false`).
- Credly's website terms (info.credly.com/website-terms-of-service) prohibit robots, scrapers and
  automated collection without written permission from Pearson, so live pages were not collected.
- Databricks' own credential site has many archived URLs (2,000+ from 2022 on), but these are
  individual earners' credential pages captured at random. Their count measures crawling, not
  issuance.

**Result: fail.** No issued counts are published, Databricks is not on Credly, and only two
peers have sparse snapshots. Not collected.

## 2. Customer-story pages

**Approach.** Two dating methods were tested.

(a) Current sitemaps (found through each site's robots.txt). Customer-story URLs are listed for five
vendors, but `lastmod` is a last-edit date, not a publication date: Databricks gives no lastmod
(459 URLs), Confluent stamps all 89 stories with today's date, MongoDB's 295 dates are all 2025-26,
Elastic's 271 are mostly 2025-26. Sitemaps describe the current set only and cannot give a history.
Not used.

(b) Wayback CDX first capture. For each vendor path prefix, the CDX API was queried with
`collapse=urlkey` and `filter=statuscode:200`, which returns each archived URL once with its earliest
successful capture. URLs were reduced to a story slug (query strings, language variants and listing
pages dropped), merged across each vendor's URL restructures, and dated by the earliest capture of
any of their URLs. Paths used:

| Vendor | Paths (prefixes) | First crawl |
|---|---|---|
| Databricks | databricks.com/customers/<company>[/<story>] (2021 also /customers-4/) | 2018-12 |
| Snowflake | resources.snowflake.com/case-study/ (2019-23), /en/why-snowflake/customers/ (2023-24), /en/customers/all-customers/case-study/ (2024-), /customers/ | 2019-04 |
| MongoDB | mongodb.com/customers/ (to 2024), /solutions/customer-case-studies/ (2024-) | 2013-09 |
| Datadog | datadoghq.com/case-studies/ | 2019-08 |
| Elastic | elastic.co/customers/ | 2019-09 |
| Confluent | confluent.io/customers/ | 2018-10 |

**History recovered.** New stories by first-capture calendar year (2027 = Nov-Dec 2026, partial):

| Year | Databricks | Snowflake | MongoDB | Datadog | Elastic | Confluent |
|---|---|---|---|---|---|---|
| 2019 | 36 | 49 | 2 | 5 | 54 | 7 |
| 2020 | 22 | 52 | 0 | 1 | 22 | 11 |
| 2021 | 39 | 58 | 46 | 20 | 21 | 17 |
| 2022 | 36 | 36 | 36 | 4 | 25 | 23 |
| 2023 | 49 | 19 | 31 | 5 | 45 | 16 |
| 2024 | 142 | 76 | 71 | 15 | 32 | 16 |
| 2025 | 137 | 61 | 72 | 33 | 44 | 21 |
| 2026 (to Oct) | 199 | 27 | 72 | 53 | 35 | 4 |

Totals: Databricks 661 stories (589 distinct companies; Databricks also publishes several stories per
company under /customers/<company>/<product>), Snowflake 379, MongoDB 373, Elastic 292, Datadog 136,
Confluent 118.

**Completeness check.** Story slugs in today's sitemaps were matched against the archived set:
Databricks 558 of 637, MongoDB 292 of 294, Datadog 129 of 134, Elastic 270 of 271, Confluent 89 of 89
(Snowflake's sitemap index lists no case-study URLs). The missing ones are mostly the newest stories,
which the archive has not yet crawled, and Databricks' newer product sub-stories.

**Noise.**
- First capture lags publication by an unknown, crawl-dependent interval, and the archive crawls in
  bursts. A quarter is flagged in the notes column when its count is at least 3x the median of the four
  quarters either side and at least 10. Flags since 2021: Databricks Q1 FY25 (quarter ending
  2024-04-30, 84 stories, 59 of them first captured in the week of 15 April 2024: a crawl burst that
  picked up older stories), Datadog Q2 FY22 (15, 13 captured on 2021-06-21), Datadog Q4 FY24 (10),
  MongoDB Q4 FY21 (22, a late-November 2020 crawl), Confluent Q4 FY22 (12).
- Restructures: MongoDB and Databricks kept slugs when they moved paths, so merging by slug removes
  double counts. Snowflake replaced long title slugs (resources.snowflake.com, 2019-23) with short
  company slugs in 2023-24. 101 re-posted stories were merged where the short slug leads the older
  title slug (e.g. "kfc" and "kfc-enhances-data-sharing-..."); without this, the quarters ending
  2024-01-31 and 2024-04-30 showed 72 and 58 new stories. Re-posts whose slugs differ remain as
  residual double counts in early 2024.
- Left-censoring: stories published before a path was first crawled are dated to the first crawl
  (notes column).
- Recent quarters are understated (crawl lag), and the current quarter is partial.
- Vendor behaviour: the count reflects marketing output (Databricks has sharply increased story
  production since 2024) as much as customer wins. Use growth relative to the vendor's own history and
  cross-vendor comparison with care.

**Result: pass.** Free, no login, all six vendors, history from 2019 or earlier. Collected.

Outputs:
- Collector: src/collectors/customer_stories.py (raw: data/raw/wayback_customer_stories/2026-12-06/)
- data/processed/step3b/customer_stories_quarterly.csv (metrics new_customer_stories,
  new_customer_names, and their cumulative sums, per fiscal quarter; notes carry flags)
- data/processed/step3b/customer_stories_slugs.csv (one row per story with first capture and URL)

## 3. Databricks Asset Bundles on GitHub

**Approach.** GitHub code search API (token from .env, free) for `filename:databricks.yml`. The API
returns at most 1,000 results per query, so the query was sliced by file size into 12 slices of
377-881 files each (`size:0..125` ... `size:4001..400000`). The slice totals sum to the unsliced
total of 6,672 files. Paging returned 5,765 distinct (repository, path) pairs (86%); the search API
returns fewer items than its reported totals. For each pair, a GraphQL query read the owner type,
repository createdAt / pushedAt / fork / archived flags, and the default-branch commit history of the
file (up to 100 commits; only 2 files exceeded 100, so the first commit is exact for the rest).

Files in Databricks' own organisations (databricks, databrickslabs, databricks-solutions,
databricks-industry-solutions, databricks-demos, databricks-academy) were excluded: 1,368 files. The
remaining 4,397 files sit in 3,136 repositories owned by 2,434 accounts: 162 organisations and 2,272
personal accounts.

**History recovered.** First commit of the bundle file, by year (all 5,765 files): 2020: 1,
2021: 8, 2022: 6, 2023: 105, 2024: 317, 2025: 1,143, 2026: 4,185. Asset Bundles entered public preview
in 2023 and became generally available in 2024, so the earlier files are other uses of the file name.
Owners by fiscal quarter (excluding Databricks' organisations):

| Quarter end | Starting (all) | Active (all) | Stopped (all) | Starting (orgs) | Active (orgs) |
|---|---|---|---|---|---|
| 2023-10-31 | 15 | 16 | 1 | 0 | 0 |
| 2024-04-30 | 21 | 35 | 2 | 1 | 2 |
| 2024-10-31 | 56 | 80 | 6 | 5 | 9 |
| 2025-04-30 | 55 | 82 | 12 | 5 | 10 |
| 2025-10-31 | 131 | 175 | 40 | 8 | 14 |
| 2026-04-30 | 379 | 460 | 37 | 26 | 40 |
| 2026-10-31 | 660 | 810 | 88 | 36 | 56 |

Definitions: starting = owner's first commit of any databricks.yml in the quarter; active = at least
one commit touching databricks.yml in the quarter; stopped = the owner's latest repository push falls
four quarters before the quarter (a full year without a push).

**Coverage limits.**
- Public repositories only. Production bundles mostly live in private repositories, which is why
  organisations are only 162 of 2,434 owners; the public series is dominated by individuals learning
  or demonstrating the tool.
- Code search indexes only the default branch, and only files that exist today. Repositories that
  removed the file, were deleted or made private are invisible, so "stopped" is understated and
  older quarters are understated (survivorship). No archived repositories appeared in the results.
- The 1,000-result cap was handled by size slicing, but paging recovered 86% of the reported total;
  GitHub also does not index every repository.
- Activity is measured from commits to the bundle file, not all repository activity; pushed_at gives
  only the latest push, so "stopped" relies on a single date per owner.
- Strong recent acceleration (2026) partly reflects bundle templates in Databricks' own tools and
  AI-generated projects, not only new production users.

**Result against the rule.** No login (a free token suffices) and Databricks coverage hold. History
fails the 2021 test: the product dates from 2023, and meaningful counts start in late 2023. There is
no peer equivalent, as the plan states. Collected as the Databricks-only exhibit the plan anticipates,
not as a peer-comparable signal; with about 11 usable quarters, of which the early ones hold
single-digit organisation counts, it is not suitable for model fitting.

Outputs:
- Collector: src/collectors/github_bundles.py (raw: data/raw/github_bundles/2026-12-06/)
- data/processed/step3b/github_bundles_quarterly.csv (metrics bundle_owners_{starting,active,
  stopped,cumulative}_{all,Organization,User})
- data/processed/step3b/github_bundles_repos.csv (one row per repository and file path)

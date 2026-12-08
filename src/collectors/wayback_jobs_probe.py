"""Step 4c feasibility check, idea 1: open roles from archived job boards (research/step4c_probes.md).

Stage A: list the Wayback Machine's archived copies (HTTP 200) of each candidate job-board address
from 2021, and count the fiscal quarters that have at least one copy. Each CDX answer is saved as a
raw snapshot. Stage B (separate run) reads sample copies to see whether the role count can be read.

Usage: uv run python -m src.collectors.wayback_jobs_probe
"""
import time

import pandas as pd
import requests

from src.collectors.common import fiscal_quarter, save_raw, snapshot_dir

CDX = "https://web.archive.org/cdx/search/cdx"
UA = {"User-Agent": "altdata-research-probe/0.1"}
CANDIDATES = {
    "DBX": ["boards.greenhouse.io/databricks", "boards-api.greenhouse.io/v1/boards/databricks/jobs",
            "www.databricks.com/company/careers/open-positions", "databricks.com/company/careers/open-positions"],
    "SNOW": ["careers.snowflake.com/us/en/search-results", "careers.snowflake.com/us/en", "boards.greenhouse.io/snowflakecomputing",
             "jobs.lever.co/snowflake", "careers.snowflake.com"],
    "MDB": ["boards.greenhouse.io/mongodb", "boards-api.greenhouse.io/v1/boards/mongodb/jobs", "www.mongodb.com/careers/departments"],
    "DDOG": ["boards.greenhouse.io/datadog", "boards-api.greenhouse.io/v1/boards/datadog/jobs", "careers.datadoghq.com/all-jobs"],
    "ESTC": ["jobs.elastic.co", "jobs.elastic.co/jobs", "boards.greenhouse.io/elastic", "www.elastic.co/about/careers"],
    "CFLT": ["boards.greenhouse.io/confluent", "jobs.ashbyhq.com/confluent", "careers.confluent.io/jobs", "careers.confluent.io"],
}


def cdx(url: str) -> list:
    params = {"url": url, "output": "json", "from": "2021", "to": "2026", "filter": "statuscode:200",
              "fl": "timestamp,original,mimetype,length,digest"}
    for attempt in range(4):
        try:
            r = requests.get(CDX, params=params, headers=UA, timeout=90)
            if r.status_code == 200:
                rows = r.json() if r.text.strip() else []
                return rows
            time.sleep(5 * (attempt + 1))
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"CDX failed for {url}")


def main() -> None:
    out = snapshot_dir("wayback_jobs")
    summary = []
    for ent, urls in CANDIDATES.items():
        for u in urls:
            rows = cdx(u)
            save_raw(out / f"cdx_{u.replace('/', '_')}.json.gz", CDX, rows, {"url": u, "from": "2021", "to": "2026", "filter": "statuscode:200"})
            data = rows[1:] if rows else []
            ts = pd.to_datetime([d[0] for d in data], format="%Y%m%d%H%M%S") if data else pd.DatetimeIndex([])
            ts = ts[(ts >= "2021-02-01") & (ts < "2026-11-01")]
            qs = sorted({fiscal_quarter(t) for t in ts})
            summary.append({"entity": ent, "url": u, "copies": len(ts), "quarters": len(qs),
                            "first": ts.min().date() if len(ts) else None, "last": ts.max().date() if len(ts) else None})
            print(summary[-1], flush=True)
            time.sleep(1.5)
    pd.DataFrame(summary).to_csv(out / "summary.csv", index=False)


if __name__ == "__main__":
    main()

"""New public GitHub repositories mentioning each platform, per month (family `github_repos`).

Pre-registered in research/step3_candidates.md section 11: repositories created in each calendar
month whose name or description contains the term, excluding each company's own organisations.
Source: GitHub search API (/search/repositories), total_count per query. Counts are of
repositories that still exist (deleted ones are missing).

The search API allows 30 requests a minute with a token; the collector sleeps 2.1 s between calls,
is resumable (one raw file per term and month) and stops on a rate-limit error.

Usage: uv run python -m src.collectors.github_repos
"""
import os
import time

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, RAW, ROOT, fiscal_quarter, load_raw, save_raw, snapshot_dir

load_dotenv(ROOT / ".env")
URL = "https://api.github.com/search/repositories"
TERMS = {
    "DBX": ("databricks", ["databricks", "databrickslabs", "databricks-industry-solutions", "databricks-demos"]),
    "SNOW": ("snowflake", ["Snowflake-Labs", "snowflakedb"]),
    "BQ": ("bigquery", ["googleapis", "GoogleCloudPlatform"]),
    "MDB": ("mongodb", ["mongodb", "mongodb-labs", "mongodb-developer"]),
    "DDOG": ("datadog", ["DataDog"]),
    "ESTC": ("elasticsearch", ["elastic"]),
    "CFLT": ("confluent", ["confluentinc"]),
}
MONTHS = pd.date_range("2015-01-01", "2026-11-01", freq="MS")


def query(term: str, orgs: list[str], m: pd.Timestamp) -> str:
    end = m + pd.offsets.MonthEnd(0)
    excl = " ".join(f"-user:{o}" for o in orgs)
    return f"{term} in:name,description created:{m:%Y-%m-%d}..{end:%Y-%m-%d} {excl}"


def fetch() -> None:
    out = snapshot_dir("github_repos")
    h = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    for ent, (term, orgs) in TERMS.items():
        for m in MONTHS:
            name = f"{ent}_{m:%Y-%m}.json.gz"
            if list((RAW / "github_repos").glob(f"*/{name}")):
                continue
            q = query(term, orgs, m)
            for attempt in range(3):
                r = requests.get(URL, params={"q": q, "per_page": 1}, headers=h, timeout=60)
                if r.status_code in (403, 429):
                    wait = int(r.headers.get("Retry-After", 0)) or max(int(r.headers.get("X-RateLimit-Reset", time.time() + 60)) - int(time.time()), 5)
                    time.sleep(min(wait + 2, 120))
                    continue
                break
            r.raise_for_status()
            d = r.json()
            if d.get("incomplete_results"):
                print("incomplete results:", q)
            save_raw(out / name, URL, {"total_count": d["total_count"], "incomplete_results": d.get("incomplete_results")}, {"q": q})
            time.sleep(2.1)
        print(ent, "done")


def build() -> pd.DataFrame:
    rows = []
    for f in sorted((RAW / "github_repos").glob("*/*.json.gz")):
        raw = load_raw(f)
        ent, mon = f.name.replace(".json.gz", "").split("_")
        rows.append({"month": mon + "-01", "entity": ent, "new_repos": raw["data"]["total_count"],
                     "incomplete": raw["data"]["incomplete_results"], "retrieved_at": raw["retrieved_at"]})
    df = pd.DataFrame(rows).drop_duplicates(["month", "entity"], keep="last").sort_values(["entity", "month"])
    df["fiscal_quarter"] = pd.to_datetime(df.month).map(fiscal_quarter)
    (PROCESSED / "step3").mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "step3" / "github_repos_monthly.csv", index=False)
    return df


if __name__ == "__main__":
    fetch()
    build()

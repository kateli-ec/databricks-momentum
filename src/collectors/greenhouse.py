"""Open roles from public Greenhouse job boards (dashboard item D1). Snapshot only: no history.

Databricks is the subject; MongoDB, Datadog and Elastic boards are saved for context
(Snowflake and Confluent are not on Greenhouse: their board tokens return 404).

Function classification (rule, applied to the root of each job's department tree):
- go_to_market: Sales, Field Engineering, Professional Services, Customer Success, Marketing,
  plus Support (filed under Engineering but customer-facing) and Deal Desk (filed under Product).
- r_and_d: Engineering, Engineering - Pipeline, Executive Engineering - Pipeline, Product,
  Security, University Recruiting - Engineering / - Product.
- g_and_a: G&A, IT, People, Mosaic Migration.
- other: anything else (including "No Department").
Region comes from the job's office tree (top-level office), falling back to location text.

Usage: uv run python -m src.collectors.greenhouse
"""
import pandas as pd
import requests

from src.collectors.common import PROCESSED, load_raw, now_utc, save_raw, snapshot_dir

BOARDS = ["databricks", "mongodb", "datadog", "elastic"]
BASE = "https://boards-api.greenhouse.io/v1/boards/{b}/{ep}"
DAY = "2026-12-05"

GTM_ROOTS = {"Sales", "Field Engineering", "Professional Services", "Customer Success", "Marketing"}
RD_ROOTS = {"Engineering", "Engineering - Pipeline", "Executive Engineering - Pipeline", "Product", "Security"}
GA_ROOTS = {"G&A", "IT", "People", "Mosaic Migration"}
GTM_LEAVES = {"Support", "Deal Desk"}
RD_LEAVES = {"University Recruiting - Engineering", "University Recruiting - Product"}


def fetch() -> None:
    d = snapshot_dir("greenhouse", DAY)
    for b in BOARDS:
        for ep in ["jobs?content=true", "departments", "offices"]:
            name = ep.split("?")[0]
            path = d / f"{b}_{name}.json.gz"
            if path.exists():
                continue
            url = BASE.format(b=b, ep=ep)
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            data = r.json()
            if name == "jobs":  # drop full HTML descriptions to keep the snapshot small, keep everything else
                for j in data.get("jobs", []):
                    j["content_chars"] = len(j.pop("content", "") or "")
            save_raw(path, url, data, {"board": b})


def _tree(items: list[dict]) -> dict:
    by = {x["id"]: x for x in items}

    def chain(i):
        out = []
        while i in by:
            out.append(by[i]["name"].strip())
            i = by[i].get("parent_id")
        return out  # leaf ... root
    return {i: chain(i) for i in by}


def classify(leaf: str, root: str) -> str:
    if leaf in GTM_LEAVES:
        return "go_to_market"
    if leaf in RD_LEAVES:
        return "r_and_d"
    if root in GTM_ROOTS:
        return "go_to_market"
    if root in RD_ROOTS:
        return "r_and_d"
    if root in GA_ROOTS:
        return "g_and_a"
    return "other"


def build() -> pd.DataFrame:
    d = snapshot_dir("greenhouse", DAY)
    rows = []
    for b in BOARDS:
        jobs_raw = load_raw(d / f"{b}_jobs.json.gz")
        deps = _tree(load_raw(d / f"{b}_departments.json.gz")["data"]["departments"])
        offs = _tree(load_raw(d / f"{b}_offices.json.gz")["data"]["offices"])
        for j in jobs_raw["data"]["jobs"]:
            dep_chain = deps.get(j["departments"][0]["id"], ["No Department"]) if j.get("departments") else ["No Department"]
            off_chain = offs.get(j["offices"][0]["id"], []) if j.get("offices") else []
            rows.append({
                "board": b, "job_id": j["id"], "title": j["title"],
                "location": (j.get("location") or {}).get("name"),
                "department": dep_chain[0], "department_root": dep_chain[-1],
                "function": classify(dep_chain[0], dep_chain[-1]),
                "office": off_chain[0] if off_chain else None,
                "region": off_chain[-1] if off_chain else None,
                "first_published": j.get("first_published"), "updated_at": j.get("updated_at"),
                "snapshot_retrieved_at": jobs_raw["retrieved_at"],
            })
    df = pd.DataFrame(rows)
    out = PROCESSED / "step3"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "greenhouse_jobs_snapshot.csv", index=False)
    summ = df.groupby(["board", "function", "region"], dropna=False).size().rename("open_roles").reset_index()
    summ.to_csv(out / "greenhouse_roles_by_function_region.csv", index=False)
    return df


if __name__ == "__main__":
    fetch()
    df = build()
    print(df.groupby(["board", "function"]).size().unstack(fill_value=0))
    print(df[df.board == "databricks"].region.value_counts(dropna=False))

"""Databricks Asset Bundle files (`databricks.yml`) in public GitHub repositories (Step 3b Part 5).

Probe and method: research/step3b_part5_probe.md, section 3.

1. Code search (/search/code, token required) for `filename:databricks.yml`. The API returns at most
   1,000 results per query, so the query is sliced by file size (`size:lo..hi`) and a slice is split
   again until each holds at most 1,000 files. One raw file per slice and page.
2. GraphQL, per (repository, path): owner type and login, repository createdAt / pushedAt / isFork /
   isArchived, and the commit history of that file on the default branch (up to 100 commits; the
   oldest is the first bundle commit when totalCount <= 100). One raw file per batch of 25.
3. build(): quarterly counts per owner, aligned to Databricks fiscal quarters.

Coverage limits: only public repositories, only files on the default branch, only files that still
exist (removed bundles and deleted repositories are invisible, so "stopped" is understated), and code
search is not exhaustive (GitHub does not index every repository).

Usage: uv run python -m src.collectors.github_bundles [fetch|meta|build]
"""
import os
import sys
import time

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, RAW, ROOT, fiscal_quarter_end, load_raw, save_raw, snapshot_dir

load_dotenv(ROOT / ".env")
SOURCE = "github_bundles"
SEARCH = "https://api.github.com/search/code"
GQL = "https://api.github.com/graphql"
QUERY = "filename:databricks.yml"
MAX_SIZE = 400_000  # code search indexes files up to 384 KB
DATABRICKS_ORGS = {"databricks", "databrickslabs", "databricks-industry-solutions", "databricks-demos",
                   "databricks-solutions", "databricks-academy"}


def _headers() -> dict:
    return {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}


def _get(params: dict) -> dict:
    for _ in range(6):
        r = requests.get(SEARCH, params=params, headers=_headers(), timeout=60)
        if r.status_code in (403, 429):
            reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 60))
            wait = int(r.headers.get("Retry-After", 0)) or max(reset - int(time.time()), 5)
            time.sleep(min(wait + 2, 120))
            continue
        r.raise_for_status()
        time.sleep(6.5)  # code search: 10 requests a minute
        return r.json()
    raise RuntimeError(f"rate limited repeatedly: {params}")


def _count(lo: int, hi: int) -> int:
    return _get({"q": f"{QUERY} size:{lo}..{hi}", "per_page": 1})["total_count"]


def slices(lo: int = 0, hi: int = MAX_SIZE) -> list[tuple[int, int, int]]:
    """Split the size range until each slice holds at most 1,000 files."""
    n = _count(lo, hi)
    if n <= 1000 or lo == hi:
        return [(lo, hi, n)]
    mid = (lo + hi) // 2 if hi < MAX_SIZE else min(hi, max(lo * 2, 4000))
    return slices(lo, mid) + slices(mid + 1, hi)


def fetch() -> None:
    out = snapshot_dir(SOURCE)
    total = _get({"q": QUERY, "per_page": 1})
    save_raw(out / "search_total.json.gz", SEARCH, {"total_count": total["total_count"]}, {"q": QUERY})
    for lo, hi, n in slices():
        q = f"{QUERY} size:{lo}..{hi}"
        print(q, n)
        for page in range(1, min(10, -(-n // 100)) + 1):
            name = out / f"search_{lo}_{hi}_p{page:02d}.json.gz"
            if name.exists():
                continue
            d = _get({"q": q, "per_page": 100, "page": page})
            items = [{"path": i["path"], "name": i["name"], "sha": i["sha"],
                      "repo": i["repository"]["full_name"], "repo_node_id": i["repository"]["node_id"],
                      "owner": i["repository"]["owner"]["login"], "owner_type": i["repository"]["owner"]["type"],
                      "fork": i["repository"]["fork"]} for i in d["items"]]
            save_raw(name, SEARCH, {"total_count": d["total_count"], "incomplete_results": d["incomplete_results"],
                                    "items": items}, {"q": q, "per_page": 100, "page": page})
            if len(items) < 100:
                break


def search_items() -> pd.DataFrame:
    rows = []
    for f in sorted((RAW / SOURCE).glob("*/search_*_p*.json.gz")):
        rows += load_raw(f)["data"]["items"]
    df = pd.DataFrame(rows)
    return df[df.name == "databricks.yml"].drop_duplicates(["repo", "path"])


FIELDS = """owner { __typename login } createdAt pushedAt isFork isArchived
  defaultBranchRef { target { ... on Commit { history(path: %s, first: 100) {
    totalCount nodes { committedDate } } } } }"""


def meta() -> None:
    out = snapshot_dir(SOURCE)
    pairs = search_items()[["repo", "path"]].values.tolist()
    for b in range(0, len(pairs), 25):
        name = out / f"meta_{b:05d}.json.gz"
        if list((RAW / SOURCE).glob(f"*/{name.name}")):
            continue
        batch = pairs[b:b + 25]
        parts = []
        for k, (repo, path) in enumerate(batch):
            owner, rname = repo.split("/", 1)
            parts.append(f'r{k}: repository(owner: "{owner}", name: "{rname}") {{ {FIELDS % ("%s" % _q(path))} }}')
        query = "query { " + "\n".join(parts) + " rateLimit { remaining } }"
        for _ in range(5):
            r = requests.post(GQL, json={"query": query}, headers=_headers(), timeout=120)
            if r.status_code in (403, 429, 502):
                time.sleep(30)
                continue
            break
        r.raise_for_status()
        d = r.json()
        data = d.get("data") or {}
        res = [{"repo": repo, "path": path, "result": data.get(f"r{k}")} for k, (repo, path) in enumerate(batch)]
        save_raw(name, GQL, {"results": res, "errors": [e.get("message") for e in d.get("errors", [])]},
                 {"pairs": batch})
        time.sleep(1)
        if b % 500 == 0:
            print(b, len(pairs), (data.get("rateLimit") or {}).get("remaining"))


def _q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def repo_table() -> pd.DataFrame:
    rows = []
    for f in sorted((RAW / SOURCE).glob("*/meta_*.json.gz")):
        for x in load_raw(f)["data"]["results"]:
            r = x["result"]
            if not r:
                continue
            h = (((r.get("defaultBranchRef") or {}).get("target") or {}).get("history")) or {}
            dates = sorted(n["committedDate"] for n in h.get("nodes", []))
            rows.append({"repo": x["repo"], "path": x["path"], "owner": r["owner"]["login"],
                         "owner_type": r["owner"]["__typename"], "created_at": r["createdAt"],
                         "pushed_at": r["pushedAt"], "fork": r["isFork"], "archived": r["isArchived"],
                         "file_commits": h.get("totalCount"), "first_commit": dates[0] if dates else None,
                         "first_commit_exact": bool(dates) and h.get("totalCount", 0) <= 100,
                         "commit_dates": dates})
    return pd.DataFrame(rows)


def build() -> pd.DataFrame:
    rt = repo_table()
    rt = rt[~rt.owner.str.lower().isin(DATABRICKS_ORGS) & ~rt.fork & rt.first_commit.notna()]
    asof = pd.Timestamp(max(load_raw(f)["retrieved_at"] for f in (RAW / SOURCE).glob("*/meta_*.json.gz")))
    asof = asof.tz_convert(None)
    rows = []
    for otype, g in [("all", rt), ("Organization", rt[rt.owner_type == "Organization"]),
                     ("User", rt[rt.owner_type == "User"])]:
        first = g.groupby("owner").first_commit.min().map(lambda t: fiscal_quarter_end(pd.Timestamp(t).tz_convert(None)))
        commits = g[["owner", "commit_dates"]].explode("commit_dates").dropna()
        commits["qe"] = pd.to_datetime(commits.commit_dates).dt.tz_convert(None).map(fiscal_quarter_end)
        active = commits.drop_duplicates(["owner", "qe"]).groupby("qe").owner.nunique()
        last_push = g.groupby("owner").pushed_at.max().map(lambda t: pd.Timestamp(t).tz_convert(None))
        # stopped in quarter Q: last push falls in the quarter four quarters before Q (no push for a year)
        stop_q = last_push.map(lambda t: fiscal_quarter_end(fiscal_quarter_end(t) + pd.DateOffset(months=12)))
        stop_q = stop_q[stop_q <= fiscal_quarter_end(asof)]
        lo = min(set(first) | set(active.index))
        qes = sorted({fiscal_quarter_end(d) for d in pd.date_range(lo - pd.DateOffset(months=2), asof, freq="MS")})
        cum = 0
        for qe in qes:
            start = int((first == qe).sum())
            cum += start
            stopped = int((stop_q == qe).sum())
            note = f"owner_type={otype}; owners with a databricks.yml on a public default branch at {asof:%Y-%m-%d}"
            if qe == fiscal_quarter_end(asof):
                note += "; partial quarter"
            rows += [{"entity": "DBX", "quarter_end": qe.date(), "metric": f"bundle_owners_starting_{otype}", "value": start, "notes": note + "; first commit of databricks.yml (oldest of up to 100 file commits)"},
                     {"entity": "DBX", "quarter_end": qe.date(), "metric": f"bundle_owners_active_{otype}", "value": int(active.get(qe, 0)), "notes": note + "; at least one commit touching databricks.yml in the quarter"},
                     {"entity": "DBX", "quarter_end": qe.date(), "metric": f"bundle_owners_stopped_{otype}", "value": stopped, "notes": note + "; last repository push four quarters earlier (survivors only, understated)"},
                     {"entity": "DBX", "quarter_end": qe.date(), "metric": f"bundle_owners_cumulative_{otype}", "value": cum, "notes": note}]
    df = pd.DataFrame(rows)
    (PROCESSED / "step3b").mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "step3b" / "github_bundles_quarterly.csv", index=False)
    rt.drop(columns="commit_dates").to_csv(PROCESSED / "step3b" / "github_bundles_repos.csv", index=False)
    return df


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("fetch", "all"):
        fetch()
    if step in ("meta", "all"):
        meta()
    if step in ("build", "all"):
        print(build().tail(20).to_string())

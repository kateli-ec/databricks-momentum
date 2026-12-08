"""GitHub activity for Databricks-backed open-source projects (context item C1).

For apache/spark, delta-io/delta, mlflow/mlflow, unitycatalog/unitycatalog:
- repo metadata snapshot (stars, forks, open issues today);
- monthly new stars from the stargazers API with timestamps. GitHub serves at most
  400 pages x 100 = 40,000 stargazers, oldest first, so Spark (44.7k stars) is truncated:
  its monthly series is valid only up to the month of the 40,000th star (`stars_capped`);
- monthly commits on the default branch and unique commit authors, from /commits paged by
  month since 2016-01.

Raw pages are trimmed before saving (stars: starred_at only; commits: sha, author date and
login/name; no e-mail addresses) to keep the repository small and free of personal data.
Needs GITHUB_TOKEN in .env (never printed).

Usage: uv run python -m src.collectors.github
"""
import os
import time

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, ROOT, fiscal_quarter, load_raw, save_raw, snapshot_dir

load_dotenv(ROOT / ".env")
REPOS = ["apache/spark", "delta-io/delta", "mlflow/mlflow", "unitycatalog/unitycatalog"]
API = "https://api.github.com"
DAY = "2026-12-05"
STAR_CAP = 40_000
COMMITS_FROM = pd.Timestamp("2016-01-01")
COMMITS_TO = pd.Timestamp("2026-12-01")  # last complete month ends Nov 30


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                      "X-GitHub-Api-Version": "2022-11-28"})
    return s


def _get(s, url, params=None, accept="application/vnd.github+json"):
    for wait in (0, 10, 30, 60):
        time.sleep(wait)
        r = s.get(url, params=params, headers={"Accept": accept}, timeout=60)
        if r.status_code == 403 and r.headers.get("X-RateLimit-Remaining") == "0":
            reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 60))
            time.sleep(max(0, reset - time.time()) + 5)
            continue
        if r.status_code in (502, 503, 504):
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()


def _slug(repo):
    return repo.replace("/", "__")


def fetch() -> None:
    d = snapshot_dir("github", DAY)
    s = _session()
    for repo in REPOS:
        p = d / f"{_slug(repo)}_repo.json.gz"
        if not p.exists():
            url = f"{API}/repos/{repo}"
            save_raw(p, url, _get(s, url).json(), {"repo": repo})
        # stargazers (oldest first), trimmed to starred_at, one file per repo
        p = d / f"{_slug(repo)}_stargazers.json.gz"
        url = f"{API}/repos/{repo}/stargazers"
        probe = s.get(url, params={"per_page": 1}, headers={"Accept": "application/vnd.github.star+json"}, timeout=60)
        if probe.status_code in (401, 403):
            # The fine-grained token in .env is refused here ("Resource not accessible by personal access
            # token"); the endpoint also rejects anonymous calls. Skip stars rather than fail the source.
            print(f"stargazers unavailable for {repo}: HTTP {probe.status_code}")
        elif not p.exists():
            stars, page = [], 1
            while page <= STAR_CAP // 100:
                r = _get(s, url, {"per_page": 100, "page": page}, accept="application/vnd.github.star+json")
                batch = r.json()
                stars += [x["starred_at"] for x in batch]
                if len(batch) < 100:
                    break
                page += 1
            save_raw(p, url, {"starred_at": stars, "pages": page, "cap": STAR_CAP},
                     {"repo": repo, "per_page": 100, "accept": "application/vnd.github.star+json"})
        # commits by month, trimmed
        p = d / f"{_slug(repo)}_commits.json.gz"
        if not p.exists():
            url = f"{API}/repos/{repo}/commits"
            out = []
            for m in pd.date_range(COMMITS_FROM, COMMITS_TO - pd.offsets.MonthBegin(1), freq="MS"):
                since, until = m.isoformat() + "Z", (m + pd.offsets.MonthBegin(1)).isoformat() + "Z"
                page = 1
                while True:
                    r = _get(s, url, {"since": since, "until": until, "per_page": 100, "page": page})
                    batch = r.json()
                    for c in batch:
                        out.append({"sha": c["sha"], "date": c["commit"]["author"]["date"],
                                    "login": (c.get("author") or {}).get("login"),
                                    "name": c["commit"]["author"].get("name")})
                    if len(batch) < 100:
                        break
                    page += 1
            save_raw(p, url, {"commits": out}, {"repo": repo, "from": str(COMMITS_FROM.date()),
                                                 "to_exclusive": str(COMMITS_TO.date()), "per_page": 100})


def build() -> pd.DataFrame:
    d = snapshot_dir("github", DAY)
    frames, meta = [], []
    for repo in REPOS:
        info = load_raw(d / f"{_slug(repo)}_repo.json.gz")["data"]
        meta.append({"repo": repo, "stars_today": info["stargazers_count"], "forks_today": info["forks_count"],
                     "open_issues_today": info["open_issues_count"], "created_at": info["created_at"]})
        sp = d / f"{_slug(repo)}_stargazers.json.gz"
        if sp.exists():
            st = load_raw(sp)["data"]
            sd = pd.to_datetime(pd.Series(st["starred_at"]), utc=True).dt.tz_localize(None)
            capped = len(sd) >= STAR_CAP
            stars = sd.dt.to_period("M").dt.to_timestamp().value_counts().rename("new_stars")
        else:  # stargazer history not collected (token refused); stars appear only in the repo snapshot
            sd, capped, stars = None, False, pd.Series(dtype="float64", name="new_stars")
        cm = pd.DataFrame(load_raw(d / f"{_slug(repo)}_commits.json.gz")["data"]["commits"]).drop_duplicates("sha")
        cm["month"] = pd.to_datetime(cm.date, utc=True).dt.tz_localize(None).dt.to_period("M").dt.to_timestamp()
        cm["who"] = cm.login.fillna("name:" + cm.name.fillna(""))
        commits = cm.groupby("month").agg(commits=("sha", "size"), unique_authors=("who", "nunique"))
        df = pd.concat([stars, commits], axis=1).sort_index()
        df.index.name = "month"
        df = df.reset_index()
        df["repo"] = repo
        last_ok = sd.max().to_period("M").to_timestamp() if capped else None
        # if capped, the month holding the 40,000th star is incomplete and later months are missing
        df["stars_capped"] = capped
        df["stars_collected"] = sd is not None
        if capped:
            df.loc[df.month >= last_ok, "new_stars"] = pd.NA
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out = out[out.month < COMMITS_TO]
    out["fiscal_quarter"] = out.month.map(fiscal_quarter)
    dest = PROCESSED / "step3"
    dest.mkdir(parents=True, exist_ok=True)
    out[["repo", "month", "fiscal_quarter", "new_stars", "commits", "unique_authors", "stars_capped", "stars_collected"]].to_csv(
        dest / "github_monthly.csv", index=False)
    pd.DataFrame(meta).to_csv(dest / "github_repos_snapshot.csv", index=False)
    return out


if __name__ == "__main__":
    fetch()
    out = build()
    print(out.groupby("repo").agg(first=("month", "min"), last=("month", "max"), 
                                  commits=("commits", "sum")))

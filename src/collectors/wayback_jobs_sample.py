"""Step 4c feasibility check, idea 1, stage B: can the open-role count be read from archived copies?

Reads the stage A CDX listings, picks one archived copy per company-address per calendar year
(the first copy of July, or the nearest), downloads the copy as archived (id_ mode, no Wayback
toolbar), saves it as a raw snapshot, and reports simple markers of a readable role count: links to
individual postings, and embedded totals.

Usage: uv run python -m src.collectors.wayback_jobs_sample
"""
import re
import time

import pandas as pd
import requests

from src.collectors.common import RAW, load_raw, save_raw, snapshot_dir

UA = {"User-Agent": "altdata-research-probe/0.1"}
USE = {
    "DBX": ["www.databricks.com/company/careers/open-positions"],
    "SNOW": ["careers.snowflake.com/us/en/search-results", "careers.snowflake.com/us/en"],
    "MDB": ["www.mongodb.com/careers/departments"],
    "DDOG": ["careers.datadoghq.com/all-jobs", "boards-api.greenhouse.io/v1/boards/datadog/jobs"],
    "ESTC": ["jobs.elastic.co", "www.elastic.co/about/careers"],
    "CFLT": ["careers.confluent.io", "jobs.ashbyhq.com/confluent"],
}
MARKERS = {
    "posting_links": r"(?:gh_jid=\d+|/jobs?/\d{5,}|/job/[A-Za-z0-9-]{6,}|jobs\.ashbyhq\.com/confluent/[0-9a-f-]{20,}|boards\.greenhouse\.io/\w+/jobs/\d+)",
    "total_fields": r"(?:\"totalHits\"\s*:\s*\d+|\"total\"\s*:\s*\d+|\"totalCount\"\s*:\s*\d+|\b\d{2,4}\s+(?:open\s+)?(?:jobs|positions|roles|results)\b)",
}


def main() -> None:
    day = sorted((RAW / "wayback_jobs").glob("*/summary.csv"))[-1].parent
    out = snapshot_dir("wayback_jobs")
    rep = []
    for ent, urls in USE.items():
        for u in urls:
            rows = load_raw(day / f"cdx_{u.replace('/', '_')}.json.gz")["data"][1:]
            if not rows:
                continue
            df = pd.DataFrame(rows, columns=["timestamp", "original", "mimetype", "length", "digest"])
            df["t"] = pd.to_datetime(df["timestamp"], format="%Y%m%d%H%M%S")
            for y, g in df.groupby(df["t"].dt.year):
                pick = g.iloc[(g["t"] - pd.Timestamp(f"{y}-07-01")).abs().argsort().iloc[0]]
                src = f"https://web.archive.org/web/{pick.timestamp}id_/{pick.original}"
                f = out / f"sample_{ent}_{u.replace('/', '_')}_{pick.timestamp}.json.gz"
                if f.exists():
                    html = load_raw(f)["data"]
                else:
                    r = None
                    for attempt in range(4):
                        try:
                            r = requests.get(src, headers=UA, timeout=90)
                            if r.status_code == 200:
                                break
                        except requests.RequestException:
                            pass
                        time.sleep(6 * (attempt + 1))
                    if r is None or r.status_code != 200:
                        rep.append({"entity": ent, "url": u, "copy": pick.timestamp, "status": "download failed"})
                        continue
                    html = r.text
                    save_raw(f, src, html, {"entity": ent, "address": u, "timestamp": pick.timestamp})
                    time.sleep(2)
                links = set(re.findall(MARKERS["posting_links"], html))
                totals = re.findall(MARKERS["total_fields"], html, flags=re.I)[:3]
                rep.append({"entity": ent, "url": u, "copy": pick.timestamp, "bytes": len(html),
                            "posting_links": len(links), "totals": "; ".join(totals)})
                print(rep[-1], flush=True)
    pd.DataFrame(rep).to_csv(out / "sample_report.csv", index=False)


if __name__ == "__main__":
    main()

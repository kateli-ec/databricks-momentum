"""Step 4c feasibility check, idea 2: Tranco website ranks (research/step4c_probes.md).

For each quarter end on both panel calendars from 2019 to Oct 2026 (the feasibility check used Databricks'
quarter ends from Q1 FY22; the forecast tests use the full history and each company's own quarter ends), find the Tranco daily list for that
day (or the nearest earlier day with one), record its configuration (which underlying rankings it
combines), download the full top-1M list, and keep the rows for the six domains. The full list is not
stored (about 22 MB each); its SHA-256 and row count are recorded so the extract can be verified.

Output: data/raw/tranco/<day>/list_<date>.json.gz per quarter end;
        data/processed/step4/tranco_ranks.csv (quarter x domain, rank, providers).

Usage: uv run python -m src.collectors.tranco_probe
"""
import hashlib
import time

import pandas as pd
import requests

from src.collectors.common import PROCESSED, fiscal_quarter, load_raw, save_raw, snapshot_dir

API = "https://tranco-list.eu/api/lists/date/{d}"
UA = {"User-Agent": "altdata-research-probe/0.1"}
DOMAINS = {"databricks.com": "DBX", "snowflake.com": "SNOW", "mongodb.com": "MDB",
           "datadoghq.com": "DDOG", "elastic.co": "ESTC", "confluent.io": "CFLT"}


def get(url: str, **kw) -> requests.Response:
    for attempt in range(6):
        r = requests.get(url, headers=UA, timeout=180, **kw)
        if r.status_code == 200:
            return r
        time.sleep(10 * (attempt + 1))
    raise SystemExit(f"{url}: HTTP {r.status_code}")


def quarter_ends() -> list[pd.Timestamp]:
    """Quarter ends on both calendars the panel uses: Jan/Apr/Jul/Oct (Databricks, Snowflake, MongoDB,
    Elastic) and Mar/Jun/Sep/Dec (Datadog, Confluent), from Apr 2019 (the earliest archived list checked) to Oct 2026."""
    ends = pd.date_range("2019-04-30", "2026-10-31", freq="ME")
    return [t for t in ends if t.month in (1, 3, 4, 6, 7, 9, 10, 12)]


def fetch() -> None:
    out = snapshot_dir("tranco")
    for qe in quarter_ends():
        f = out / f"list_{qe.date()}.json.gz"
        if f.exists():
            continue
        meta, day = None, qe
        for back in range(8):
            d = (qe - pd.Timedelta(days=back)).date()
            m = get(API.format(d=d)).json()
            time.sleep(2)
            if m.get("available") and not m.get("failed"):
                meta, day = m, d
                break
        if meta is None:
            if qe < pd.Timestamp("2019-07-01"):
                print(qe.date(), "no list (before Tranco's archive starts)", flush=True)
                continue
            raise SystemExit(f"no list within 7 days before {qe.date()}")
        body = get(meta["download"]).content
        time.sleep(2)
        lines = body.decode().splitlines()
        rows = [l.split(",") for l in lines if l.split(",")[-1] in DOMAINS]
        data = {"meta": meta, "list_date": str(day), "full_list_sha256": hashlib.sha256(body).hexdigest(),
                "full_list_rows": len(lines), "rows": [{"rank": int(r[0]), "domain": r[1]} for r in rows]}
        save_raw(f, meta["download"], data, {"quarter_end": str(qe.date()), "domains": list(DOMAINS)})
        print(qe.date(), day, meta["configuration"]["providers"], data["rows"], flush=True)


def build() -> pd.DataFrame:
    day = sorted((snapshot_dir("tranco").parent).glob("*/list_*.json.gz"))[-1].parent
    recs = []
    for f in sorted(day.glob("list_*.json.gz")):
        d = load_raw(f)["data"]
        qe = pd.Timestamp(f.stem.replace("list_", "").replace(".json", ""))
        ranks = {r["domain"]: r["rank"] for r in d["rows"]}
        for dom, ent in DOMAINS.items():
            recs.append({"quarter_end": qe.date(), "fiscal_quarter": fiscal_quarter(qe), "entity": ent, "domain": dom,
                         "rank": ranks.get(dom), "list_id": d["meta"]["list_id"], "list_date": d["list_date"],
                         "providers": "+".join(sorted(d["meta"]["configuration"]["providers"]))})
    df = pd.DataFrame(recs)
    out = PROCESSED / "step4"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "tranco_ranks.csv", index=False)
    return df


if __name__ == "__main__":
    fetch()
    print(build().pivot(index="quarter_end", columns="entity", values="rank").to_string())

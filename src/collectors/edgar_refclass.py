"""Reference class for the direction contest (research/direction_contest.md, section 1).

Stage 1 (screen): SEC XBRL frames for CY2010Q1-CY2026Q2, three revenue tags. A company passes if one quarter
had revenue >= $250M and YoY >= 30% against its own figure four frames earlier. SIC codes for passers come
from the SEC submissions API; SIC 7370-7379 are kept. Output: data/processed/refclass/screen.csv (one row
per passing company, with SIC, its first qualifying quarter and the business-model tag column left empty for
review).

Stage 2 (panel, --panel): companyfacts for every company in data/processed/refclass/members.csv (kept and
dropped, for the sensitivity), parsed with src/collectors/edgar.py's quarterly(); output data/processed/refclass/revenue_quarterly.csv.

Raw responses: data/raw/edgar_refclass/<date>/ (gzipped JSON with source URL and retrieval time).

Usage: uv run python -m src.collectors.edgar_refclass            # screen
       uv run python -m src.collectors.edgar_refclass --panel    # panel
"""
import gzip
import json
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors import edgar

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
OUT = ROOT / "data" / "processed" / "refclass"
TAGS = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"]
FRAME = "https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/{p}.json"
SUB = "https://data.sec.gov/submissions/CIK{cik}.json"
FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
PERIODS = [f"CY{y}Q{q}" for y in range(2009, 2027) for q in range(1, 5) if (y, q) <= (2026, 2)]


def get(url, snap: Path, name: str):
    f = snap / f"{name}.json.gz"
    if f.exists():
        return json.loads(gzip.decompress(f.read_bytes()))["data"]
    r = requests.get(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"]}, timeout=60)
    time.sleep(0.15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    f.write_bytes(gzip.compress(json.dumps({"source_url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(), "data": r.json()}).encode()))
    return r.json()


def screen(snap: Path) -> pd.DataFrame:
    rows = []
    for p in PERIODS:
        seen = set()
        for tag in TAGS:
            j = get(FRAME.format(tag=tag, p=p), snap, f"frame_{tag}_{p}")
            for x in (j or {}).get("data", []):
                if x["cik"] in seen:
                    continue
                seen.add(x["cik"])
                rows.append({"cik": x["cik"], "name": x["entityName"], "period": p, "rev": x["val"]})
    f = pd.DataFrame(rows)
    f["idx"] = f.period.map({p: i for i, p in enumerate(PERIODS)})
    prev = f.assign(idx=f.idx + 4)[["cik", "idx", "rev"]].rename(columns={"rev": "rev_ya"})
    f = f.merge(prev, on=["cik", "idx"], how="left")
    f["yoy"] = f.rev / f.rev_ya - 1
    hit = f[(f.rev >= 250e6) & (f.yoy >= 0.30) & (f.period >= "CY2010Q1")]
    first = hit.sort_values("idx").groupby("cik").first().reset_index()
    out = []
    for r in first.itertuples():
        s = get(SUB.format(cik=f"{r.cik:010d}"), snap, f"sub_{r.cik}")
        sic = int(s["sic"]) if s and str(s.get("sic", "")).isdigit() else None
        out.append({"cik": r.cik, "name": r.name, "ticker": (s.get("tickers") or [""])[0] if s else "", "sic": sic,
                    "sic_description": s.get("sicDescription", "") if s else "", "first_qualifying": r.period,
                    "n_qualifying_quarters": int((hit.cik == r.cik).sum())})
    d = pd.DataFrame(out)
    print(f"{len(d)} companies pass size+growth; {d.sic.between(7370, 7379).sum()} in SIC 7370-7379")
    return d[d.sic.between(7370, 7379)].sort_values("name")


def panel(snap: Path) -> pd.DataFrame:
    m = pd.read_csv(OUT / "members.csv")          # all SIC 7370-7379 passers; the business-model filter is applied in the model
    frames = []
    for r in m.itertuples():
        j = get(FACTS.format(cik=f"{r.cik:010d}"), snap, f"facts_{r.cik}")
        edgar.COMPANIES[r.ticker] = (f"{r.cik:010d}", r.name, "")
        q = edgar.quarterly(r.ticker, j)
        q["cik"], q["source_url"] = r.cik, FACTS.format(cik=f"{r.cik:010d}")
        frames.append(q)
    return pd.concat(frames)


if __name__ == "__main__":
    snap = ROOT / "data" / "raw" / "edgar_refclass" / date.today().isoformat()
    snap.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    if "--panel" in sys.argv:
        p = panel(snap)
        p.to_csv(OUT / "revenue_quarterly.csv", index=False, date_format="%Y-%m-%d", float_format="%.4f")
        print(p.groupby("ticker").agg(n=("end", "size"), first=("end", "min"), last=("end", "max")).to_string())
    else:
        d = screen(snap)
        d.to_csv(OUT / "screen.csv", index=False)
        print(d.to_string())

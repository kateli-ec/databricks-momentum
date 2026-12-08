"""SEC filing mentions: distinct companies whose filings mention each data platform (family `sec_mentions`).

Pre-registered in research/step3_candidates.md, section 10.E.

Source: EDGAR full-text search, https://efts.sec.gov/LATEST/search-index (covers 2001+), queried one
calendar month at a time per term, 100 hits per page. Each page is saved as a raw snapshot.

Forms: 10-K, 10-Q, 8-K, S-1, S-4, 20-F, 6-K, 40-F, 424B4. The `forms` filter matches on the root form,
so "S-1" also returns S-1/A (checked 2026-12-06: "S-1" returned 10 S-1 + 15 S-1/A hits); listing
the base forms therefore covers amendments. Fund holding reports (N-PORT, N-CSR, 13F) are not in
the list. Hits are per document (a filing's exhibits are separate hits), so filings are
de-duplicated by accession number. The named company's own CIK is excluded (for BigQuery,
Alphabet and Google).

Outputs (data/processed/step3/):
- sec_mentions_hits.csv: one row per filing x mentioning company (self excluded)
- sec_mentions_monthly.csv: month, entity, distinct_companies_month, distinct_companies_ttm
  (distinct companies over the 12 months ending that month, provided for every month)

Usage: uv run python -m src.collectors.sec_mentions
"""
import os
import time

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, RAW, ROOT, fiscal_quarter, load_raw, save_raw, snapshot_dir

load_dotenv(ROOT / ".env")

URL = "https://efts.sec.gov/LATEST/search-index"
FORMS = "10-K,10-Q,8-K,S-1,S-4,20-F,6-K,40-F,424B4"
START, END = "2015-01-01", "2026-11-30"
TERMS = {"DBX": '"Databricks"', "SNOW": '"Snowflake"', "BQ": '"BigQuery"', "MDB": '"MongoDB"',
         "DDOG": '"Datadog"', "ESTC": '"Elasticsearch"', "CFLT": '"Confluent Cloud"'}
SELF_CIKS = {"SNOW": {"0001640147"}, "MDB": {"0001441816"}, "DDOG": {"0001561550"}, "ESTC": {"0001707753"},
             "CFLT": {"0001699838"}, "BQ": {"0001652044", "0001288776"}, "DBX": set()}
PAGE, MAX_FROM = 100, 9900


def _get(params: dict) -> dict:
    for attempt in range(5):
        r = requests.get(URL, params=params, headers={"User-Agent": os.environ["SEC_USER_AGENT"]}, timeout=60)
        time.sleep(0.15)
        if r.status_code in (429, 500, 502, 503):
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def _windows():
    for m in pd.date_range(START, END, freq="MS"):
        yield m, min(m + pd.offsets.MonthEnd(0), pd.Timestamp(END))


def fetch() -> None:
    out = snapshot_dir("sec_mentions")
    for ent, term in TERMS.items():
        for s, e in _windows():
            frm, page = 0, 0
            while True:
                f = out / f"{ent}_{s:%Y-%m}_p{page}.json.gz"
                existing = sorted((RAW / "sec_mentions").glob(f"*/{f.name}"))
                if existing:
                    data = load_raw(existing[-1])["data"]
                else:
                    params = {"q": term, "dateRange": "custom", "startdt": f"{s:%Y-%m-%d}", "enddt": f"{e:%Y-%m-%d}",
                              "forms": FORMS, "from": frm}
                    data = _get(params)
                    # keep only what the analysis needs from each hit
                    slim = {"total": data["hits"]["total"],
                            "hits": [{"_id": h["_id"], **{k: h["_source"].get(k) for k in
                                      ("adsh", "file_date", "form", "root_forms", "ciks", "display_names")}}
                                     for h in data["hits"]["hits"]]}
                    save_raw(f, URL, slim, params)
                    data = slim
                n = len(data["hits"])
                if n < PAGE or frm + PAGE > MAX_FROM:
                    break
                frm += PAGE
                page += 1
        print(ent, "done")


def build() -> None:
    rows = []
    for f in sorted((RAW / "sec_mentions").glob("*/*.json.gz")):
        ent = f.name.split("_")[0]
        for h in load_raw(f)["data"]["hits"]:
            for i, cik in enumerate(h["ciks"] or []):
                if cik in SELF_CIKS[ent]:
                    continue
                names = h.get("display_names") or []
                rows.append({"entity": ent, "adsh": h["adsh"], "file_date": h["file_date"], "form": h["form"],
                             "cik": cik, "company": names[i] if i < len(names) else ""})
    hits = pd.DataFrame(rows).drop_duplicates(["entity", "adsh", "cik"]).sort_values(["entity", "file_date"])
    d = PROCESSED / "step3"
    d.mkdir(parents=True, exist_ok=True)
    hits.to_csv(d / "sec_mentions_hits.csv", index=False)

    hits["month"] = pd.to_datetime(hits.file_date).dt.to_period("M").dt.to_timestamp()
    months = pd.date_range(START, END, freq="MS")
    out = []
    for ent in TERMS:
        h = hits[hits.entity == ent]
        for m in months:
            win = h[(h.month > m - pd.DateOffset(months=12)) & (h.month <= m)]
            out.append({"month": m.date(), "entity": ent, "fiscal_quarter": fiscal_quarter(m),
                        "distinct_companies_month": h[h.month == m].cik.nunique(),
                        "distinct_companies_ttm": win.cik.nunique()})
    pd.DataFrame(out).to_csv(d / "sec_mentions_monthly.csv", index=False)


if __name__ == "__main__":
    fetch()
    build()

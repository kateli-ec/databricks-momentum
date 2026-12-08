"""US federal contracts and subcontracts mentioning Databricks (dashboard item D4).

Source: USAspending.gov API, spending_by_award, keyword "Databricks", contract award types
A/B/C/D (BPA call, purchase order, delivery order, definitive contract), FY2015 to date.
Prime awards are dated by Base Obligation Date and carry the award's total obligated amount
to date (all modifications), so a multi-year award lands in one quarter: lumpy by nature.
Subawards come from the same endpoint with spending_level = "subawards".

Many awards go to resellers (Carahsoft, SNAP Inc, PanAmerica, etc.) rather than Databricks
Federal LLC; `recipient_type` separates Databricks itself from resellers/integrators.

Usage: uv run python -m src.collectors.usaspending
"""
import time

import pandas as pd
import requests

from src.collectors.common import PROCESSED, fiscal_quarter, load_raw, save_raw, snapshot_dir

URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
DAY = "2026-12-05"
PERIOD = [{"start_date": "2014-10-01", "end_date": "2026-12-04"}]
AWARD_FIELDS = ["Award ID", "Recipient Name", "Start Date", "End Date", "Award Amount", "Awarding Agency",
                "Awarding Sub Agency", "Description", "Last Modified Date", "Base Obligation Date",
                "generated_internal_id"]
SUB_FIELDS = ["Sub-Award ID", "Sub-Awardee Name", "Sub-Award Date", "Sub-Award Amount", "Awarding Agency",
              "Awarding Sub Agency", "Prime Award ID", "Prime Recipient Name", "Sub-Award Description",
              "prime_award_generated_internal_id"]


def _body(level: str, page: int) -> dict:
    return {
        "filters": {"keywords": ["Databricks"], "award_type_codes": ["A", "B", "C", "D"], "time_period": PERIOD},
        "fields": AWARD_FIELDS if level == "awards" else SUB_FIELDS,
        "spending_level": level, "page": page, "limit": 100,
        "sort": "Award Amount" if level == "awards" else "Sub-Award Amount", "order": "desc",
    }


def fetch() -> None:
    d = snapshot_dir("usaspending", DAY)
    for level in ["awards", "subawards"]:
        page = 1
        while True:
            path = d / f"{level}_p{page:03d}.json.gz"
            if path.exists():
                data = load_raw(path)["data"]
            else:
                body = _body(level, page)
                r = requests.post(URL, json=body, timeout=120)
                r.raise_for_status()
                data = r.json()
                save_raw(path, URL, data, {"method": "POST", "body": body})
                time.sleep(0.5)
            if not data.get("page_metadata", {}).get("hasNext"):
                break
            page += 1


def _rtype(name: str) -> str:
    n = (name or "").upper()
    return "databricks" if "DATABRICKS" in n else "reseller_or_integrator"


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = snapshot_dir("usaspending", DAY)
    rows = []
    for p in sorted(d.glob("awards_p*.json.gz")):
        for x in load_raw(p)["data"]["results"]:
            rows.append({"level": "prime", "award_id": x["Award ID"], "internal_id": x["generated_internal_id"],
                         "date": x.get("Base Obligation Date") or x.get("Start Date"),
                         "recipient": x["Recipient Name"], "agency": x["Awarding Agency"],
                         "sub_agency": x.get("Awarding Sub Agency"), "amount": x["Award Amount"],
                         "description": x.get("Description"), "prime_recipient": None})
    for p in sorted(d.glob("subawards_p*.json.gz")):
        for x in load_raw(p)["data"]["results"]:
            rows.append({"level": "sub", "award_id": x["Sub-Award ID"],
                         "internal_id": f'{x.get("prime_award_generated_internal_id")}|{x["Sub-Award ID"]}|{x.get("Sub-Award Date")}',
                         "date": x.get("Sub-Award Date"), "recipient": x["Sub-Awardee Name"],
                         "agency": x["Awarding Agency"], "sub_agency": x.get("Awarding Sub Agency"),
                         "amount": x["Sub-Award Amount"], "description": x.get("Sub-Award Description"),
                         "prime_recipient": x.get("Prime Recipient Name")})
    df = pd.DataFrame(rows).drop_duplicates(["level", "internal_id"])
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["recipient_type"] = df.recipient.map(_rtype)
    df["fiscal_quarter"] = df.date.map(fiscal_quarter)
    out = PROCESSED / "step3"
    out.mkdir(parents=True, exist_ok=True)
    df.sort_values(["level", "date"]).to_csv(out / "usaspending_awards.csv", index=False)
    q = (df.assign(qe=df.date.dt.to_period("Q-JAN").dt.end_time.dt.normalize())
         .groupby(["level", "fiscal_quarter", "qe"], as_index=False)
         .agg(n_awards=("internal_id", "size"), amount_usd=("amount", "sum"))
         .sort_values(["level", "qe"]).rename(columns={"qe": "quarter_end"}))
    q.to_csv(out / "usaspending_quarterly.csv", index=False)
    return df, q


if __name__ == "__main__":
    fetch()
    df, q = build()
    print(df.groupby("level").agg(n=("amount", "size"), total=("amount", "sum"), first=("date", "min"), last=("date", "max")))
    print(df[df.level == "prime"].groupby("recipient").amount.agg(["size", "sum"]).sort_values("sum", ascending=False).head(10))

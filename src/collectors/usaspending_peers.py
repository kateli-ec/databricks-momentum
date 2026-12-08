"""US federal prime contract awards for Databricks' peers (Step 3b, Part 3 federal customer groups).

Mirrors src/collectors/usaspending.py exactly (endpoint, contract award types A-D, period
2014-10-01 to 2026-12-04, fields, 100 per page sorted by Award Amount desc, paging on hasNext),
with one keyword per request instead of "Databricks": Snowflake, MongoDB, Datadog, Elastic,
Confluent. Prime awards only (subawards are optional in the plan and not needed for groups).
Databricks reuses the existing snapshot data/raw/usaspending/2026-12-05/awards_p*.json.gz.

Keywords are pre-registered and not filtered: "Elastic" and "Snowflake" also match unrelated
words; the noise level is measured by reading a sample and reported, not removed.

Raw: data/raw/usaspending/<date>/awards__<keyword>_p<NNN>.json.gz
Usage: uv run python -m src.collectors.usaspending_peers
"""
import time

import requests

from src.collectors.common import load_raw, save_raw, snapshot_dir
from src.collectors.usaspending import AWARD_FIELDS, PERIOD, URL

PEER_KEYWORDS = ["Snowflake", "MongoDB", "Datadog", "Elastic", "Confluent"]
DAY = "2026-12-06"


def _body(keyword: str, page: int) -> dict:
    return {
        "filters": {"keywords": [keyword], "award_type_codes": ["A", "B", "C", "D"], "time_period": PERIOD},
        "fields": AWARD_FIELDS,
        "spending_level": "awards", "page": page, "limit": 100,
        "sort": "Award Amount", "order": "desc",
    }


def fetch(day: str = DAY) -> None:
    d = snapshot_dir("usaspending", day)
    for kw in PEER_KEYWORDS:
        page = 1
        while True:
            path = d / f"awards__{kw.lower()}_p{page:03d}.json.gz"
            if path.exists():
                data = load_raw(path)["data"]
            else:
                body = _body(kw, page)
                for attempt in range(5):
                    r = requests.post(URL, json=body, timeout=120)
                    if r.status_code < 500:
                        break
                    time.sleep(10 * (attempt + 1))
                r.raise_for_status()
                data = r.json()
                save_raw(path, URL, data, {"method": "POST", "body": body})
                time.sleep(0.5)
            if not data.get("page_metadata", {}).get("hasNext"):
                break
            page += 1
        print(kw, "pages", page, flush=True)


if __name__ == "__main__":
    fetch()

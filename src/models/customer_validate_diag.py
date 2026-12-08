"""Step 3b diagnostic (not used to choose): does the SEC relationship result survive without
investment-holding mentions? The pre-registered partner rule includes the keyword "invest", which
also catches funds, SPACs and holding companies reporting a stake in the platform. Here a partner
sentence matched only by "invest" is treated as other, filings are relabelled, and the SEC revenue
tests are rerun unchanged. Reported as a sensitivity; the pre-registered result stands.

Output: data/processed/step3b/diag_sec_no_invest.csv
Usage: uv run python -m src.models.customer_validate_diag
"""
import re

import pandas as pd

from src.models import customer_validate as cv

S3B = cv.S3B
PARTNER_NO_INVEST = re.compile(r"\b(partner|partnership|alliance|integrat|certified|available on|marketplace|connector)", re.I)


def main() -> None:
    s = pd.read_csv(S3B / "sec_sentences.csv.gz", parse_dates=["file_date"])
    p = s.label == "partner"
    s.loc[p & ~s.sentence.str.contains(PARTNER_NO_INVEST), "label"] = "other"
    keep = s[s.label.isin(["customer", "partner"])][["entity", "cik", "adsh", "file_date"]].drop_duplicates()
    ev = keep.rename(columns={"cik": "unit", "file_date": "date"})[["unit", "entity", "date"]]
    gr = cv.build_groups(ev, cv.comp_dates())
    feat = cv.features(gr, "sec_noinvest")
    panel, dbx, horizon = cv.test_4b(feat)
    out = pd.concat([pd.DataFrame(panel).assign(test="panel"), pd.DataFrame(dbx).assign(test="dbx"),
                     pd.DataFrame(horizon).assign(test="horizon")], ignore_index=True)
    out.to_csv(S3B / "diag_sec_no_invest.csv", index=False)
    removed = int((p & (s.label == "other")).sum())
    print("partner sentences reclassified:", removed)
    print(gr[gr.entity == "DBX"].tail(6)[["quarter_end", "active", "new", "active_share", "new_share"]].to_string())
    P = pd.DataFrame(panel)
    print(P[P.target == "yoy"][["variant", "lead", "ratio", "comps_better", "n_comps_tested", "passes"]].round(3).to_string())
    print(pd.DataFrame(dbx).round(3).to_string())


if __name__ == "__main__":
    main()

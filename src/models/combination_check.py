"""After-the-fact check: would another way of combining the six contest models have done better than C2?

Not registered and not eligible to change the base case. It answers a reviewer's question: why the median of all
six, rather than the mean of all six or a median of selected models? Scored on the same reference-class cases as the
registered contest (src/models/direction_contest.py), one and two quarters ahead. Databricks is not scored here.

Writes data/processed/refclass/combination_check.csv.
"""
import pandas as pd

from src.models.forecast import PROCESSED

SIX = ["B1", "B2", "B3", "NN", "M1", "FADE"]
NO_NN = ["B1", "B2", "B3", "M1", "FADE"]
TRIO = ["B1", "M1", "FADE"]
VARIANTS = [  # id, label, members, how, note
    ("C2", "Median of six (C2, base case)", SIX, "median", "Registered"),
    ("mean6", "Mean of six", SIX, "mean", "Not registered"),
    ("med5", "Median of five (drop NN)", NO_NN, "median", "Not registered; NN dropped only because it scored worst"),
    ("mean5", "Mean of five (drop NN)", NO_NN, "mean", "Not registered; NN dropped only because it scored worst"),
    ("med3", "Median of B1, M1, FADE", TRIO, "median", "Not registered"),
    ("C1", "Mean of B1, M1, FADE (C1)", TRIO, "mean", "Registered"),
    ("B1", "Growth holds (B1)", ["B1"], "mean", "Registered; the benchmark"),
]


def main() -> None:
    cases = pd.read_csv(PROCESSED / "refclass" / "cases.csv")
    out = []
    for vid, label, members, how, note in VARIANTS:
        row = {"id": vid, "combination": label, "members": ", ".join(members), "how": how, "note": note}
        for h in (1, 2):
            c = cases[cases.h == h]
            w = c.pivot_table(index=["ticker", "date"], columns="model", values="forecast").dropna(subset=SIX)
            actual = c.drop_duplicates(["ticker", "date"]).set_index(["ticker", "date"]).actual.reindex(w.index)
            fc = w[members].median(axis=1) if how == "median" else w[members].mean(axis=1)
            row[f"cases_h{h}"] = len(w)
            row[f"mae_h{h}"] = round(100 * (actual - fc).abs().mean(), 2)
        out.append(row)
    df = pd.DataFrame(out)
    df.to_csv(PROCESSED / "refclass" / "combination_check.csv", index=False)
    print(df[["combination", "cases_h1", "mae_h1", "cases_h2", "mae_h2"]].to_string(index=False))


if __name__ == "__main__":
    main()

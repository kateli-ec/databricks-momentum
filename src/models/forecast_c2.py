"""C2 base case for the Step 5 forecast (direction contest, research/direction_contest.md; Kate confirmed 2026-12-06).

C2 = median of B1, B2, B3, NN, M1 and FADE, with M1 and FADE fitted on the reference class. This module returns
C2's point forecast on every draw from the Jul 2026 origin (h = 1, 2 and the h = 4 extrapolation) and C2's
out-of-sample residuals on the reference class, which set its ranges (same fan and calibration rule as Step 5).
"""
import pandas as pd

from src.models import direction_contest as C


def c2_inputs():
    C.H = (1, 2, 4)
    try:
        d = C.panel()
        cases, pairs = C.refclass_cases(d)
        _, allm, _ = C.peer_series(d)
        live = C.dbx(pairs, allm, live=True)
    finally:
        C.H = (1, 2)
    point = {c["h"]: c["C2"] for c in live}
    rc = cases[cases.model == "C2"].rename(columns={"ticker": "entity"}).copy()
    rc["origin"] = rc.origin.map(lambda s: pd.Period(s, freq="Q").to_timestamp(how="end").normalize() + pd.offsets.MonthEnd(0))
    return point, rc[["entity", "origin", "h", "model", "forecast", "actual", "resid"]]

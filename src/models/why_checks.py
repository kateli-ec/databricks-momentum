"""Step 7 of the revised plan: the "why" behind the forecast.

1. Segment check (cross-check only): how much of the year's net-new run-rate the disclosed product lines explain.
2. Growth split (cross-check only): the retention the base case implies if new customers add a peer-like 5-15
   points of growth.
3. Debates and risks, each tied to the monitors of step 6 (data/processed/step5/monitors.csv).

Outputs (data/processed/step5/): why_segments.csv, why_growth_split.csv, debates.csv

Usage: uv run python -m src.models.why_checks
"""
import numpy as np
import pandas as pd

from src.models import forecast as F

S5 = F.S5
ROOT = F.PROCESSED.parents[1]


def main() -> None:
    q = pd.read_csv(F.PROCESSED / "step2" / "databricks_quarterly.csv").set_index("period_end")
    g = pd.read_csv(ROOT / "data" / "ground_truth" / "arr_disclosures.csv")
    seg = g[g.metric.isin(["ai_run_rate", "warehousing_run_rate", "lakebase_run_rate"]) & (g.kind == "actual") & (g.source_type == "company")]
    # 1. segment check: latest company figure per line, and the figure about a year earlier
    rows = []
    for m, x in seg.groupby("metric"):
        x = x[x.period_end.isin(q.index)].sort_values("period_end")      # fiscal quarter-ends only, to match the rebuilt total
        now = x.iloc[-1]
        ya = x[pd.to_datetime(x.period_end) <= pd.Timestamp(now.period_end) - pd.Timedelta(days=80)]
        prev = ya.iloc[0] if len(ya) else None        # earliest company figure at least a quarter earlier
        tot_now = q.loc[now.period_end, "rr_p50"] if now.period_end in q.index else np.nan
        tot_prev = q.loc[prev.period_end, "rr_p50"] if prev is not None and prev.period_end in q.index else np.nan
        rows.append({"id": m, "line": {"ai_run_rate": "AI products", "warehousing_run_rate": "Data warehousing (Databricks SQL / Lakehouse)",
                                        "lakebase_run_rate": "Lakebase (operational database)"}[m],
                     "period_now": now.period_end, "run_rate_now_floor": now.value_usd_m, "share_of_total_now_pct": 100 * now.value_usd_m / tot_now,
                     "period_prev": prev.period_end if prev is not None else None, "run_rate_prev_floor": prev.value_usd_m if prev is not None else np.nan,
                     "line_net_new_floors_diff": now.value_usd_m - prev.value_usd_m if prev is not None else np.nan,
                     "total_net_new_same_span": tot_now - tot_prev,
                     "share_of_total_net_new_pct_indicative": 100 * (now.value_usd_m - prev.value_usd_m) / (tot_now - tot_prev) if prev is not None else np.nan,
                     "stated_yoy_pct": now.stated_yoy_pct, "source_url": now.source_url})
    # AI between two figures that are not stacked floors: "recently exceeding $1B" (Sep 2025, about $1B) and $1.7B stated (Jun 2026, press);
    # the change between two floors has no bound, so the share of growth is read over this span instead, against the rebuilt total
    # interpolated to the same dates. Indicative: the September figure is a floor stated as just crossed.
    mo = pd.read_csv(F.PROCESSED / "step2" / "databricks_monthly.csv", parse_dates=["date"]).set_index("date").p50
    def tot(d):
        d = pd.Timestamp(d)
        return float(mo.reindex(mo.index.union([d])).interpolate("time")[d])
    ai = g[(g.metric == "ai_run_rate") & (g.kind == "actual")].sort_values("period_end")
    a0 = ai[ai.period_end_basis == "intra_quarter"].iloc[0]          # first statement, "recently exceeding"
    a1 = ai.iloc[-1]                                                   # latest statement
    t0, t1 = tot(a0.period_end), tot(a1.period_end)
    days = (pd.Timestamp(a1.period_end) - pd.Timestamp(a0.period_end)).days
    rows.append({"id": "ai_stated_span", "line": "AI products (first to latest statement)", "period_prev": a0.period_end, "run_rate_prev_floor": a0.value_usd_m,
                 "period_now": a1.period_end, "run_rate_now_floor": a1.value_usd_m, "line_net_new_floors_diff": a1.value_usd_m - a0.value_usd_m,
                 "total_net_new_same_span": t1 - t0, "share_of_total_net_new_pct_indicative": 100 * (a1.value_usd_m - a0.value_usd_m) / (t1 - t0),
                 "share_of_total_prev_pct": 100 * a0.value_usd_m / t0, "share_of_total_now_pct": 100 * a1.value_usd_m / t1,
                 "line_growth_annualised_pct": 100 * ((a1.value_usd_m / a0.value_usd_m) ** (365 / days) - 1),
                 "total_growth_annualised_pct": 100 * ((t1 / t0) ** (365 / days) - 1), "source_url": a1.source_url})
    sg = pd.DataFrame(rows)
    sg.to_csv(S5 / "why_segments.csv", index=False, float_format="%.2f")

    # 2. growth split implied by the base case
    fc = pd.read_csv(S5 / "forecast.csv").set_index("fiscal_quarter")
    dec = pd.read_csv(F.PROCESSED / "step3b" / "decomp.csv")
    comps_new = dec[dec.entity != "DBX"].dropna(subset=["new_part_p50"])
    comps_new = comps_new[comps_new.period_end >= "2024-01-01"].new_part_p50 * 100
    gs = []
    for fq in ("Q3 FY27", "Q4 FY27"):
        y = fc.loc[fq, "yoy_pct_p50"]
        for new in (5, 15):
            gs.append({"id": f"{fq}-{new}", "fiscal_quarter": fq, "base_yoy_pct": y, "new_customer_points": new, "implied_nrr_pct": 100 + y - new})
    gs = pd.DataFrame(gs)
    gs["comps_new_points_min_since_2024"] = comps_new.min()
    gs["comps_new_points_max_since_2024"] = comps_new.max()
    gs.to_csv(S5 / "why_growth_split.csv", index=False, float_format="%.2f")

    # 3. debates, each tied to monitors
    mon = pd.read_csv(S5 / "monitors.csv").set_index("id")
    ai = sg.set_index("id").loc["ai_run_rate"]
    wh = sg.set_index("id").loc["warehousing_run_rate"]
    b1 = pd.read_csv(S5 / "forecast_b1.csv").set_index("fiscal_quarter")
    reg = pd.read_csv(S5 / "forecast_registered.csv").set_index("fiscal_quarter")
    deb = [
        {"id": "durability", "debate": "Is the acceleration to 80%+ durable, or a peak?",
         "bull": f"New products are now large: AI at >${ai.run_rate_now_floor / 1000:.1f}B and warehousing at >${wh.run_rate_now_floor / 1000:.1f}B. On the stated floors, "
                 f"AI added about {ai.share_of_total_net_new_pct_indicative:.0f}% of net-new run-rate from {ai.period_prev} to {ai.period_now} and warehousing about "
                 f"{wh.share_of_total_net_new_pct_indicative:.0f}% from {wh.period_prev} to {wh.period_now}, so growth no longer rests on the core.",
         "bear": f"Growth holding at 81% needs net-new of ${b1.loc['Q3 FY27', 'net_new_p50'] / 1000:.2f}B in a quarter, 25% above the record; across 28 fast-growing "
                 "software companies after a record quarter, that happened about one time in five.",
         "our_view": f"Base case C2: a slight cooling to {fc.loc['Q3 FY27', 'yoy_pct_p50']:.0f}% in October and {fc.loc['Q4 FY27', 'yoy_pct_p50']:.0f}% in January, with net-new just above the record.",
         "signposts": "disclosure; net_new; ai_share"},
        {"id": "snowflake", "debate": "Is Databricks taking share from Snowflake, or riding the same wave?",
         "bull": "Databricks' growth premium over peers widened every year (6-10 points in FY22-23 to 35 in Q2 FY27) while peers slowed: company-specific, not a market tailwind.",
         "bear": f"Snowflake has re-accelerated ({mon.loc['snowflake', 'reading']}); if the premium narrows while both grow, the story becomes a market cycle that can turn for both.",
         "our_view": "Both can be true near term: Snowflake's acceleration is an upside signpost for Databricks' same quarter (r = 0.55 on Databricks' history), not a threat yet.",
         "signposts": "snowflake; peers"},
        {"id": "optimisation", "debate": "Can a consumption business avoid an optimisation cycle like Snowflake's in 2022-23?",
         "bull": "Retention is still above 140% and existing customers supply most growth; list prices have not risen since 2020, so spend growth is real usage.",
         "bear": "Snowflake's retention fell from 178% to 131% in 2022-23 through customers optimising spend, with new-customer growth barely moving; consumption revenue turns fast.",
         "our_view": f"The base case implies retention of about {gs[gs.fiscal_quarter == 'Q4 FY27'].implied_nrr_pct.min():.0f}-{gs[gs.fiscal_quarter == 'Q4 FY27'].implied_nrr_pct.max():.0f}% if new customers add a peer-like 5-15 points; a disclosure below 140% would break it.",
         "signposts": "nrr; early_warning; pypi_share"},
        {"id": "ai_cycle", "debate": "How exposed is the growth to the AI spending cycle?",
         "bull": f"AI is a growing share of the business (>${ai.run_rate_now_floor / 1000:.1f}B, about {ai.share_of_total_now_pct:.0f}% of the total) and pulls data workloads with it.",
         "bear": "AI budgets are the most discretionary line; AI products carry lower gross margins, and the share of AI packages in Databricks downloads fell last quarter.",
         "our_view": "A risk to the margin more than to the next two quarters of revenue; the forecast does not depend on AI growth continuing at its current pace.",
         "signposts": "ai_share; sec_relationships"},
        {"id": "pricing", "debate": "Is growth coming from price or volume?",
         "bull": "Per-DBU list prices are flat since 2020 (classic Jobs was cut), so growth is usage and mix.",
         "bear": "The forced Standard-to-Premium upgrades (+37.5% on interactive compute; AWS and GCP in Oct 2025, Azure from Oct 1 2026) flatter growth in the quarters being forecast and do not repeat.",
         "our_view": "Modest, unsized upside to Q3-Q4 FY27; not adjusted for, because Databricks does not disclose the Standard share.",
         "signposts": "azure_standard"},
        {"id": "measurement", "debate": "Can the private-company numbers be trusted?",
         "bull": "The rebuild ties to dated company statements and fiscal-year revenue, and was validated on Snowflake; the case's own chart agrees within its range at most points.",
         "bear": "Databricks discloses rounded floors ('>$7B'), up to 7% below the rebuilt value, and changes what it discloses; any one headline is a weak test.",
         "our_view": "Judge the next quarters on net-new run-rate and on January, where the cases separate; the scorecard is fixed in advance.",
         "signposts": "disclosure; net_new"},
    ]
    pd.DataFrame(deb).to_csv(S5 / "debates.csv", index=False)
    pd.set_option("display.width", 250)
    print(sg.round(1).to_string())
    print(gs.round(1).to_string())
    for d in deb:
        print("-", d["debate"], "|", d["our_view"])


if __name__ == "__main__":
    main()

"""Step 3b Part 3: customer groups from HN "Who is hiring" employers and federal awarding sub-agencies.

Rules are pre-registered in research/step3b_customer_plan.md (Parts 2 and 3).

Groups at fiscal quarter t (window = the four fiscal quarters ending t):
    Active    a qualifying event in the window
    New       active at t, no event ever before the window
    Retained  active at t and active at t-4
    Lapsed    active at t-4, not active at t
    Returned  active at t, not active at t-4, active at some earlier time
Active = New + Retained + Returned. retention_rate = retained / active(t-4).
new_share / active_share = the entity's count over the sum across the platform set.

HN. Employer = text before the first "|" of a top-level post (tags replaced by spaces and HTML
unescaped, as in src.collectors.hn), lower-cased, punctuation removed, whitespace collapsed.
Posts with no "|": the first line (text before the first <p> or newline) up to 60 characters,
same normalisation. A post counts for a platform if it matches src.collectors.hn.HIRING_PATTERNS
(the hiring family has no Snowflake context-word rule; the plain pattern is used, as hn.py does).
The quarter is the fiscal quarter of the thread month. Platform set for shares: databricks,
snowflake, bigquery, redshift, mongodb, datadog, elasticsearch, kafka_confluent. databricks_any
(Databricks plus Spark/Delta/Unity terms) is also reported but is not in the share denominator.

Federal. Customer unit = Awarding Sub Agency (Awarding Agency when the sub-agency is missing);
date = Base Obligation Date (Start Date if missing), amount = Award Amount, as in
src.collectors.usaspending. Dollars by group sum the amounts of the awards dated in the window
of the units in that group (new_usd, retained_usd, active_usd).

Usage: uv run python -m src.features.customer_groups
"""
import html
import re

import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, fiscal_quarter_end, load_raw, redact, snapshot_dir
from src.collectors.hn import HIRING_PATTERNS
from src.collectors.usaspending_peers import DAY as PEER_DAY, PEER_KEYWORDS

OUT = PROCESSED / "step3b"
HN_DAY = "2026-12-05"
FED_DBX_DAY = "2026-12-05"
HN_PLATFORMS = ["databricks", "snowflake", "bigquery", "redshift", "mongodb", "datadog", "elasticsearch", "kafka_confluent"]
HN_EXTRA = ["databricks_any"]
FED_ENTITIES = ["databricks"] + [k.lower() for k in PEER_KEYWORDS]
COLS = ["entity", "quarter_end", "active", "new", "retained", "lapsed", "returned", "retention_rate", "new_share", "active_share"]


# ---------- employer normalisation ----------

def _strip(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or ""))


def normalise(s: str) -> str:
    s = re.sub(r"[^\w\s]|_", "", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def employer(raw_html: str) -> tuple[str, bool]:
    """Return (normalised employer, had_pipe)."""
    text = _strip(raw_html)
    if "|" in text:
        return normalise(redact(text.split("|", 1)[0])), True
    first = re.split(r"<p>|\n", raw_html or "", maxsplit=1)[0]
    return normalise(redact(_strip(first).strip()[:60])), False


# ---------- group logic ----------

def quarter_grid(start, end) -> list[pd.Timestamp]:
    a, b = fiscal_quarter_end(start), fiscal_quarter_end(end)
    return list(pd.date_range(a, b, freq="QE-JAN"))


def groups(events: pd.DataFrame, quarters: list[pd.Timestamp], usd: bool = False) -> pd.DataFrame:
    """events: entity, unit, quarter_end (+ usd). One row per entity and quarter in `quarters`."""
    qi = {q: i for i, q in enumerate(quarters)}
    ev = events.copy()
    ev["qi"] = ev["quarter_end"].map(qi)
    if ev["qi"].isna().any():
        raise ValueError("event outside the quarter grid")
    ev["qi"] = ev["qi"].astype(int)
    rows = []
    n = len(quarters)
    for ent, g in ev.groupby("entity"):
        units = sorted(g.unit.unique())
        ui = {u: j for j, u in enumerate(units)}
        hit = np.zeros((len(units), n), dtype=bool)
        dollars = np.zeros((len(units), n))
        hit[g.unit.map(ui).values, g.qi.values] = True
        if usd:
            np.add.at(dollars, (g.unit.map(ui).values, g.qi.values), g.usd.fillna(0).values)
        cum = np.cumsum(hit, axis=1)
        dcum = np.cumsum(dollars, axis=1)

        def window(c, t):  # sum over quarters t-3..t
            return c[:, t] - (c[:, t - 4] if t >= 4 else 0)

        for t in range(n):
            act = window(cum, t) > 0
            act4 = window(cum, t - 4) > 0 if t >= 4 else np.zeros(len(units), bool)
            before = (cum[:, t - 4] > 0) if t >= 4 else np.zeros(len(units), bool)  # any event before window
            new = act & ~before
            ret = act & act4
            lap = act4 & ~act
            rtn = act & ~act4 & before
            r = {"entity": ent, "quarter_end": quarters[t], "active": int(act.sum()), "new": int(new.sum()),
                 "retained": int(ret.sum()), "lapsed": int(lap.sum()), "returned": int(rtn.sum()),
                 "retention_rate": ret.sum() / act4.sum() if act4.sum() else np.nan}
            if usd:
                w = window(dcum, t)
                r.update(new_usd=float(w[new].sum()), retained_usd=float(w[ret].sum()), active_usd=float(w[act].sum()))
            rows.append(r)
    return pd.DataFrame(rows)


def add_shares(df: pd.DataFrame, platforms: list[str]) -> pd.DataFrame:
    tot = (df[df.entity.isin(platforms)].groupby("quarter_end")[["new", "active"]].sum()
           .rename(columns={"new": "new_tot", "active": "active_tot"}).reset_index())
    df = df.merge(tot, on="quarter_end", how="left")
    df["new_share"] = df["new"] / df["new_tot"].replace(0, np.nan)
    df["active_share"] = df["active"] / df["active_tot"].replace(0, np.nan)
    return df.drop(columns=["new_tot", "active_tot"])


# ---------- HN ----------

def hn_posts(day: str = HN_DAY) -> pd.DataFrame:
    d = snapshot_dir("hn", day)
    threads = []
    for f in sorted(d.glob("hiring__*.json.gz")):
        raw = load_raw(f)
        posts = [c for c in raw["data"].get("children", []) if c.get("text")]
        threads.append((raw["params"]["month"], len(posts), posts))
    best = {}
    for month, n, posts in threads:  # one thread per month, the largest (as hn.build)
        if month not in best or n > best[month][0]:
            best[month] = (n, posts)
    rx = {k: re.compile(p, re.I) for k, p in HIRING_PATTERNS.items() if k in HN_PLATFORMS + HN_EXTRA}
    rows = []
    for month, (_, posts) in sorted(best.items()):
        for c in posts:
            text = _strip(c["text"])
            emp, pipe = employer(c["text"])
            rec = {"month": month, "post_id": c.get("id"), "employer": emp, "had_pipe": pipe}
            rec.update({k: bool(r.search(text)) for k, r in rx.items()})
            rows.append(rec)
    p = pd.DataFrame(rows)
    p["quarter_end"] = p.month.map(lambda m: fiscal_quarter_end(m + "-01"))
    return p


def build_hn(day: str = HN_DAY) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    allp = hn_posts(day)
    p = allp[allp.employer != ""]
    ev = pd.concat([p.loc[p[k], ["employer", "quarter_end"]].assign(entity=k) for k in HN_PLATFORMS + HN_EXTRA])
    ev = ev.rename(columns={"employer": "unit"}).drop_duplicates()
    qs = quarter_grid(p.month.min() + "-01", p.month.max() + "-01")
    g = add_shares(groups(ev, qs), HN_PLATFORMS)[COLS]
    emp = (ev.groupby(["unit", "entity"]).agg(first_quarter=("quarter_end", "min"), quarters_active=("quarter_end", "nunique"))
           .reset_index().rename(columns={"unit": "employer"}))
    return g, emp, allp


# ---------- federal ----------

def fed_awards() -> pd.DataFrame:
    files = [("databricks", f) for f in sorted(snapshot_dir("usaspending", FED_DBX_DAY).glob("awards_p*.json.gz"))]
    pd_dir = snapshot_dir("usaspending", PEER_DAY)
    for kw in PEER_KEYWORDS:
        files += [(kw.lower(), f) for f in sorted(pd_dir.glob(f"awards__{kw.lower()}_p*.json.gz"))]
    rows = []
    for ent, f in files:
        for x in load_raw(f)["data"]["results"]:
            rows.append({"entity": ent, "award_id": x["Award ID"], "internal_id": x["generated_internal_id"],
                         "date": x.get("Base Obligation Date") or x.get("Start Date"),
                         "recipient": x["Recipient Name"], "agency": x["Awarding Agency"],
                         "sub_agency": x.get("Awarding Sub Agency"), "amount": x["Award Amount"],
                         "description": x.get("Description"), "source_file": f"{f.parent.name}/{f.name}"})
    df = pd.DataFrame(rows).drop_duplicates(["entity", "internal_id"])
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["sub_agency_missing"] = df.sub_agency.isna() | (df.sub_agency.fillna("").str.strip() == "")
    df["unit"] = df.sub_agency.where(~df.sub_agency_missing, df.agency)
    df["quarter_end"] = df.date.map(lambda x: fiscal_quarter_end(x) if pd.notna(x) else pd.NaT)
    return df


def build_fed() -> tuple[pd.DataFrame, pd.DataFrame]:
    a = fed_awards()
    ok = a.dropna(subset=["date", "unit"])
    ev = ok[["entity", "unit", "quarter_end"]].assign(usd=ok.amount.astype(float))
    # awards with a base obligation date before FY2015 (the search period filters on action dates)
    # count as earlier activity; output starts at the first FY2015 quarter
    qs = quarter_grid(min(ok.date.min(), pd.Timestamp("2014-10-01")), ok.date.max())
    g = add_shares(groups(ev, qs, usd=True), FED_ENTITIES)
    g = g[g.quarter_end >= fiscal_quarter_end("2014-11-01")].reset_index(drop=True)
    g = g[COLS + ["new_usd", "retained_usd", "active_usd"]]
    return g, a


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    g, emp, p = build_hn()
    g.to_csv(OUT / "hn_groups_quarterly.csv", index=False)
    emp.to_csv(OUT / "hn_employers.csv", index=False)
    pe = p[p.employer != ""]
    hev = pd.concat([pe.loc[pe[k], ["employer", "month"]].assign(entity=k) for k in HN_PLATFORMS + HN_EXTRA])
    hev = hev.groupby(["employer", "entity", "month"]).size().rename("n_posts").reset_index()
    hev.to_csv(OUT / "hn_employer_events.csv", index=False)
    print(f"HN posts {len(p)}, without '|' {int((~p.had_pipe).sum())}, empty employer {int((p.employer == '').sum())}, "
          f"distinct employers {p.employer.nunique()}, groups rows {len(g)}, employer rows {len(emp)}")
    fg, a = build_fed()
    fg.to_csv(OUT / "fed_groups_quarterly.csv", index=False)
    a.sort_values(["entity", "date"]).to_csv(OUT / "fed_awards_peers.csv", index=False)
    fev = a.dropna(subset=["date", "unit"]).rename(columns={"unit": "agency_unit"})
    fev = pd.DataFrame({"agency": fev.agency_unit, "entity": fev.entity, "date": fev.date.dt.strftime("%Y-%m-%d"),
                        "amount_usd": fev.amount, "recipient": fev.recipient, "award_id": fev.award_id})
    fev.sort_values(["entity", "date"]).to_csv(OUT / "fed_agency_events.csv", index=False)
    print(f"fed awards {len(a)}, groups rows {len(fg)}")
    print(a.groupby("entity").agg(n=("amount", "size"), usd=("amount", "sum"), units=("unit", "nunique"),
                                  missing_sub=("sub_agency_missing", "sum"), no_date=("date", lambda s: s.isna().sum())))


if __name__ == "__main__":
    main()

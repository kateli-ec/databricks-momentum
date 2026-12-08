"""Step 3c: clean the collected signals and align them to quarters.

Every feature is a ratio: a numerator (the company's own activity) over a denominator that
removes platform-wide effects. Several denominators ("variants") are built for each signal
family because 2026 shows platform-wide shocks (PyPI installer shift to uv, an automated
download source switching off in Aug 2026, Stack Overflow's collapse, a Google Trends break).
Which variant to use is decided in step 3d on the comps, not here.

Peer denominators come in two forms: the sum of peers ("share_peers") and the median of peers
("share_peermed", reported as a ratio to the median peer). The median is not moved by one peer's
anomaly, such as Datadog's Wikipedia views tripling from Jan 2025 to Jan 2026 (likely automated
traffic labelled as users).

Quarterly values are ratio-of-sums over complete months only (a quarter with a missing or
partial month is dropped). Growth is in log points: yoy_log = ln(v_t / v_{t-4}).

Outputs (data/processed/step3/):
- features_monthly.csv: family, entity, variant, month, num, den, value
- features_quarterly_dbx.csv: every entity on Databricks' fiscal calendar (Jan/Apr/Jul/Oct ends)
- features_quarterly_comps.csv: each comp's features on its own reporting quarters, joined to its
  revenue growth and to the peer-average revenue growth (for the stage-1 test)

Usage: uv run python -m src.features.build_features
"""
import numpy as np
import pandas as pd

from src.collectors.common import PROCESSED, fiscal_quarter

S3 = PROCESSED / "step3"
ENTITIES = ["DBX", "SNOW", "BQ", "MDB", "DDOG", "ESTC", "CFLT"]
COMPS = ["SNOW", "MDB", "DDOG", "ESTC", "CFLT"]  # public, with exact revenue
BASKET = ["boto3", "requests", "numpy", "pip"]

PYPI_CLIENT = {"DBX": "databricks-sql-connector", "SNOW": "snowflake-connector-python",
               "BQ": "google-cloud-bigquery", "MDB": "pymongo", "DDOG": "ddtrace",
               "ESTC": "elasticsearch", "CFLT": "confluent-kafka"}
PYPI_BASKETS = {  # research/step3_candidates.md section 11
    "DBX": ["databricks-sql-connector", "dbt-databricks", "databricks-sqlalchemy", "databricks-connect"],
    "SNOW": ["snowflake-connector-python", "snowflake-snowpark-python", "dbt-snowflake", "snowflake-sqlalchemy"],
    "BQ": ["google-cloud-bigquery", "dbt-bigquery", "pandas-gbq", "sqlalchemy-bigquery"],
    "MDB": ["pymongo", "motor", "mongoengine"],
    "DDOG": ["ddtrace", "datadog", "datadog-api-client"],
    "ESTC": ["elasticsearch", "elasticsearch-dsl"],
    "CFLT": ["confluent-kafka"],
}
PYPI_DBT = {"DBX": "dbt-databricks", "SNOW": "dbt-snowflake", "BQ": "dbt-bigquery"}
PYPI_DBX_ONLY = {"pypi_sqlalchemy": "databricks-sqlalchemy", "pypi_connect": "databricks-connect"}
NPM = {"DBX": "@databricks/sql", "SNOW": "snowflake-sdk", "BQ": "@google-cloud/bigquery",
       "MDB": "mongodb", "DDOG": "dd-trace", "ESTC": "@elastic/elasticsearch", "CFLT": "kafkajs"}
WIKI = {"DBX": "Databricks", "SNOW": "Snowflake", "BQ": "BigQuery", "MDB": "MongoDB_Inc",
        "DDOG": "Datadog", "ESTC": "Elastic", "CFLT": "Confluent"}
TRENDS = {"DBX": "Databricks", "SNOW": "Snowflake", "BQ": "BigQuery", "MDB": "MongoDB",
          "DDOG": "Datadog", "ESTC": "Elastic", "CFLT": "Confluent"}
HN_MENTIONS = {"DBX": "databricks", "SNOW": "snowflake", "BQ": "bigquery", "MDB": "mongodb",
               "DDOG": "datadog", "ESTC": "elasticsearch", "CFLT": "confluent"}
# Job posts: Databricks as registered in step 3a (Databricks, Spark, Delta Lake or Unity Catalog)
HN_HIRING = {"DBX": "databricks_any", "SNOW": "snowflake", "BQ": "bigquery", "MDB": "mongodb",
             "DDOG": "datadog", "ESTC": "elasticsearch", "CFLT": "kafka_confluent"}
SO = {"DBX": ["databricks", "azure-databricks"], "SNOW": ["snowflake-cloud-data-platform"],
      "BQ": ["google-bigquery"]}

# Known breaks: months before `start` are excluded for that family (see DECISIONS.md).
FAMILY_START = {"trends": "2019-01-01"}


def _rows(family, variant, num: pd.DataFrame, den: pd.Series | pd.DataFrame) -> pd.DataFrame:
    """num: month x entity. den: month series (shared) or month x entity."""
    out = []
    for e in num.columns:
        d = den[e] if isinstance(den, pd.DataFrame) else den
        df = pd.DataFrame({"num": num[e], "den": d.reindex(num.index)}).dropna()
        df = df[df.den > 0]
        first = df.index[df.num > 0].min() if (df.num > 0).any() else None
        df = df[df.index >= first] if first is not None else df.iloc[0:0]  # drop months before first activity; later zeros are real counts
        df["family"], df["entity"], df["variant"] = family, e, variant
        out.append(df.reset_index().rename(columns={"index": "month"}))
    return pd.concat(out, ignore_index=True)


def pypi() -> pd.DataFrame:
    m = pd.read_csv(S3 / "pypi_monthly.csv", parse_dates=["month"])
    m = m[(m.installer_group != "mirror") & (~m.partial_month)]
    t = pd.read_csv(S3 / "pypi_total_monthly.csv", parse_dates=["month"]).set_index("month")
    t = t[~t.partial_month]
    allp = m.pivot_table(index="month", columns="project", values="downloads", aggfunc="sum").fillna(0)
    pip = m[m.installer_group == "pip"].pivot_table(index="month", columns="project", values="downloads", aggfunc="sum").fillna(0)
    total, basket_pip = t.downloads, pip[BASKET].sum(axis=1)
    out = []
    for family, mapping in [("pypi_client", PYPI_CLIENT), ("pypi_dbt", PYPI_DBT)]:
        a = allp[list(mapping.values())].set_axis(list(mapping), axis=1)
        p = pip[list(mapping.values())].set_axis(list(mapping), axis=1)
        out += [_rows(family, "share_total_all", a, total),
                _rows(family, "share_basket_pip", p, basket_pip),
                _rows(family, "share_peers_all", a, a.sum(axis=1)),
                _rows(family, "share_peers_pip", p, p.sum(axis=1)),
                _rows(family, "share_peermed_pip", p, p.median(axis=1))]
        if family == "pypi_client":  # SQL-warehouse peers only: Databricks, Snowflake, BigQuery
            sq = ["DBX", "SNOW", "BQ"]
            out += [_rows(family, "share_sqlpeers_all", a[sq], a[sq].sum(axis=1)),
                    _rows(family, "share_sqlpeers_pip", p[sq], p[sq].sum(axis=1))]
    have = set(allp.columns)
    if all(p in have for v in PYPI_BASKETS.values() for p in v):
        a = pd.DataFrame({e: allp[ps].sum(axis=1) for e, ps in PYPI_BASKETS.items()})
        p = pd.DataFrame({e: pip.reindex(columns=ps, fill_value=0).sum(axis=1) for e, ps in PYPI_BASKETS.items()})
        out += [_rows("pypi_basket", "share_peers_pip", p, p.sum(axis=1)),
                _rows("pypi_basket", "share_peers_all", a, a.sum(axis=1)),
                _rows("pypi_basket", "share_peermed_pip", p, p.median(axis=1))]
    for family, pkg in PYPI_DBX_ONLY.items():
        out += [_rows(family, "share_total_all", allp[[pkg]].set_axis(["DBX"], axis=1), total),
                _rows(family, "share_basket_pip", pip[[pkg]].set_axis(["DBX"], axis=1), basket_pip)]
    return pd.concat(out, ignore_index=True)


def pypi_desktop() -> pd.DataFrame:
    """Windows + macOS downloads only (human developers; CI runs Linux). Extended protocol, section 10.E."""
    f = S3 / "pypi_desktop_monthly.csv"
    if not f.exists():
        return pd.DataFrame()
    d = pd.read_csv(f, parse_dates=["month"])
    d = d[~d.partial_month]
    piv = d.pivot_table(index="month", columns="project", values="downloads", aggfunc="sum").fillna(0)
    a = piv[list(PYPI_CLIENT.values())].set_axis(list(PYPI_CLIENT), axis=1)
    basket = piv[BASKET].sum(axis=1)
    return pd.concat([_rows("pypi_desktop", "share_peers", a, a.sum(axis=1)),
                      _rows("pypi_desktop", "share_peermed", a, a.median(axis=1)),
                      _rows("pypi_desktop", "share_basket", a, basket)])


def npm() -> pd.DataFrame:
    n = pd.read_csv(S3 / "npm_monthly.csv", parse_dates=["month"])
    n = n[n.complete_month]
    piv = n.pivot_table(index="month", columns="package", values="downloads", aggfunc="sum")
    a = piv[list(NPM.values())].set_axis(list(NPM), axis=1)
    a = a.dropna()  # only months where every peer has data, so the peer total is comparable
    return pd.concat([_rows("npm", "share_peers", a, a.sum(axis=1)), _rows("npm", "share_peermed", a, a.median(axis=1))])


def wikipedia() -> pd.DataFrame:
    w = pd.read_csv(S3 / "wikipedia_monthly.csv")
    w["month"] = pd.to_datetime(w["month"])
    piv = w.pivot_table(index="month", columns="series", values="value", aggfunc="sum")
    a = piv[list(WIKI.values())].set_axis(list(WIKI), axis=1).dropna()
    tot = w.groupby("month").total_views.first()
    return pd.concat([_rows("wikipedia", "per_total", a, tot), _rows("wikipedia", "share_peers", a, a.sum(axis=1)),
                      _rows("wikipedia", "share_peermed", a, a.median(axis=1))])


def trends() -> pd.DataFrame:
    t = pd.read_csv(S3 / "trends_monthly.csv", parse_dates=["month"])
    t = t[~t.is_partial_month]
    piv = t.pivot_table(index="month", columns="company", values="interest", aggfunc="sum")
    a = piv[list(TRENDS.values())].set_axis(list(TRENDS), axis=1).dropna()
    return pd.concat([_rows("trends", "share_peers", a, a.sum(axis=1)), _rows("trends", "share_peermed", a, a.median(axis=1))])


def hn() -> pd.DataFrame:
    m = pd.read_csv(S3 / "hn_mentions_monthly.csv")
    m["month"] = pd.to_datetime(m["month"])
    m["items"] = m["stories"] + m["comments"]
    piv = m.pivot_table(index="month", columns="series", values="items", aggfunc="sum")
    a = piv[list(HN_MENTIONS.values())].set_axis(list(HN_MENTIONS), axis=1)
    tot = m.groupby("month")[["total_stories", "total_comments"]].first().sum(axis=1)
    h = pd.read_csv(S3 / "hn_hiring_monthly.csv")
    h["month"] = pd.to_datetime(h["month"])
    hp = h.pivot_table(index="month", columns="series", values="value", aggfunc="sum")
    b = hp[list(HN_HIRING.values())].set_axis(list(HN_HIRING), axis=1)
    htot = h.groupby("month").total_posts.first()
    return pd.concat([
        _rows("hn_mentions", "per_total", a, tot), _rows("hn_mentions", "share_peers", a, a.sum(axis=1)),
        _rows("hn_mentions", "share_peermed", a, a.median(axis=1)),
        _rows("hn_hiring", "per_total", b, htot), _rows("hn_hiring", "share_peers", b, b.sum(axis=1)),
        _rows("hn_hiring", "share_peermed", b, b.median(axis=1)),
    ])


def sec_mentions() -> pd.DataFrame:
    """Distinct companies mentioning each platform in SEC filings, trailing 12 months, sampled monthly
    (extended protocol, section 10.E). Entered as a monthly stock, so a quarter's value is the
    average of its three month-end TTM counts. Companies averaging < 10 per window are dropped."""
    f = S3 / "sec_mentions_monthly.csv"
    if not f.exists():
        return pd.DataFrame()
    m = pd.read_csv(f)
    m["month"] = pd.to_datetime(m["month"]).dt.to_period("M").dt.to_timestamp()
    piv = m.pivot_table(index="month", columns="entity", values="distinct_companies_ttm", aggfunc="sum")
    piv = piv.loc[piv.index >= piv.index.min() + pd.DateOffset(months=11)]  # first full 12-month window
    keep = [e for e in ENTITIES if e in piv.columns and piv[e].mean() >= 10]
    a = piv[keep].dropna()
    return pd.concat([_rows("sec_mentions", "share_peers", a, a.sum(axis=1)),
                      _rows("sec_mentions", "share_peermed", a, a.median(axis=1))])


def github_repos() -> pd.DataFrame:
    """New public repositories mentioning each platform per month (section 11)."""
    f = S3 / "github_repos_monthly.csv"
    if not f.exists():
        return pd.DataFrame()
    g = pd.read_csv(f, parse_dates=["month"])
    piv = g.pivot_table(index="month", columns="entity", values="new_repos", aggfunc="sum")
    if not set(ENTITIES) <= set(piv.columns):
        return pd.DataFrame()
    a = piv[ENTITIES].dropna()
    return pd.concat([_rows("github_repos", "share_peers", a, a.sum(axis=1)),
                      _rows("github_repos", "share_peermed", a, a.median(axis=1))])


def stackexchange_quarterly() -> pd.DataFrame:
    """Stack Overflow is collected per Databricks fiscal quarter, so it enters at quarter level."""
    s = pd.read_csv(S3 / "stackexchange_quarterly.csv", parse_dates=["quarter_end"])
    piv = s.pivot_table(index="quarter_end", columns="series", values="value", aggfunc="sum")
    tot = s.groupby("quarter_end").total_questions.first()
    a = pd.DataFrame({e: piv[tags].sum(axis=1) for e, tags in SO.items()})
    out = []
    for variant, den in [("per_total", None), ("share_peers", a.sum(axis=1))]:
        for e in a.columns:
            d = tot if den is None else den
            out.append(pd.DataFrame({"quarter_end": a.index, "num": a[e].values, "den": d.reindex(a.index).values,
                                     "family": "stackoverflow", "entity": e, "variant": variant, "months": 3}))
    so = pd.concat(out, ignore_index=True)
    return so[so.num > 0]  # quarters before the tag existed


def to_quarters(monthly: pd.DataFrame, quarter_ends: pd.DatetimeIndex) -> pd.DataFrame:
    """Ratio of sums over the 3 months ending at each quarter end; only quarters with all 3 months."""
    m = monthly.copy()
    ends = pd.DatetimeIndex(sorted(quarter_ends))
    month_to_end = {}
    for e in ends:
        for k in range(3):
            month_to_end[(e - pd.offsets.MonthBegin(1) - pd.DateOffset(months=k)).normalize().replace(day=1)] = e
    m["quarter_end"] = m["month"].map(month_to_end)
    m = m.dropna(subset=["quarter_end"])
    g = m.groupby(["family", "entity", "variant", "quarter_end"]).agg(num=("num", "sum"), den=("den", "sum"), months=("month", "nunique")).reset_index()
    return g[(g.months == 3) & (g.num > 0)]  # a quarter with no activity at all has no log value


def add_growth(q: pd.DataFrame) -> pd.DataFrame:
    q = q.sort_values(["family", "entity", "variant", "quarter_end"]).copy()
    q["value"] = q.num / q.den
    keys = ["family", "entity", "variant"]

    def lag(n):
        # match by date, not by row, so a missing quarter never pairs the wrong periods
        prev = q[keys + ["quarter_end", "value"]].copy()
        prev["quarter_end"] = prev["quarter_end"] + pd.DateOffset(months=3 * n)
        prev["quarter_end"] = prev["quarter_end"] + pd.offsets.MonthEnd(0)
        return q.merge(prev, on=keys + ["quarter_end"], how="left", suffixes=("", "_lag"))["value_lag"].values

    with np.errstate(divide="ignore", invalid="ignore"):
        q["yoy_log"] = np.log(q.value.values / lag(4))
        q["qoq_log"] = np.log(q.value.values / lag(1))
    q.loc[~np.isfinite(q.yoy_log), "yoy_log"] = np.nan
    q.loc[~np.isfinite(q.qoq_log), "qoq_log"] = np.nan
    return q


def build() -> None:
    monthly = pd.concat([pypi(), pypi_desktop(), npm(), wikipedia(), trends(), hn(), sec_mentions(), github_repos()], ignore_index=True)
    for fam, start in FAMILY_START.items():
        monthly = monthly[~((monthly.family == fam) & (monthly.month < pd.Timestamp(start)))]
    monthly["value"] = monthly.num / monthly.den
    monthly.sort_values(["family", "entity", "variant", "month"]).to_csv(S3 / "features_monthly.csv", index=False)

    # Databricks fiscal calendar
    dbx_ends = pd.date_range("2015-01-31", "2026-10-31", freq="QE-JAN")
    q = pd.concat([to_quarters(monthly, dbx_ends), stackexchange_quarterly()], ignore_index=True)
    q = add_growth(q)
    q["fiscal_quarter"] = q.quarter_end.map(fiscal_quarter)
    q.to_csv(S3 / "features_quarterly_dbx.csv", index=False)

    # Comps on their own reporting quarters
    rev = pd.read_csv(PROCESSED / "comps_revenue_quarterly.csv", parse_dates=["end"])
    rev = rev[rev.ticker.isin(COMPS)].sort_values(["ticker", "end"])
    rev["rev_yoy_log"] = rev.groupby("ticker").revenue.transform(lambda s: np.log(s / s.shift(4)))
    rev["rev_qoq_log"] = rev.groupby("ticker").revenue.transform(lambda s: np.log(s / s.shift(1)))
    lag1_end = rev.groupby("ticker").end.shift(1)
    rev.loc[((rev.end - lag1_end).dt.days - 91).abs() > 20, "rev_qoq_log"] = np.nan
    # guard: shift(4) must be one year earlier
    rev["lag4_end"] = rev.groupby("ticker").end.shift(4)
    rev.loc[(rev.end - rev.lag4_end).dt.days.sub(365).abs() > 20, "rev_yoy_log"] = np.nan
    parts = []
    for t in COMPS:
        r = rev[rev.ticker == t]
        cq = to_quarters(monthly[monthly.entity == t], pd.DatetimeIndex(r.end))
        parts.append(add_growth(cq).merge(r[["end", "revenue", "rev_yoy_log", "rev_qoq_log"]].rename(columns={"end": "quarter_end"}), on="quarter_end", how="left"))
    comps = pd.concat(parts, ignore_index=True)
    # Peer-average revenue growth for the same calendar window (comps' quarters are aligned to the
    # nearest month-end within 45 days), for share-of-peers variants: relative growth = own - peer mean.
    r2 = rev[["ticker", "end", "rev_yoy_log", "rev_qoq_log"]]
    peer = []
    for _, row in comps[["entity", "quarter_end"]].drop_duplicates().iterrows():
        others = r2[(r2.ticker != row.entity) & ((r2.end - row.quarter_end).dt.days.abs() <= 45)]
        peer.append({"entity": row.entity, "quarter_end": row.quarter_end,
                     "peer_rev_yoy_log": others.rev_yoy_log.dropna().mean() if others.rev_yoy_log.notna().any() else np.nan,
                     "peer_rev_qoq_log": others.rev_qoq_log.dropna().mean() if others.rev_qoq_log.notna().any() else np.nan,
                     "n_peers": int(others.rev_yoy_log.notna().sum())})
    comps = comps.merge(pd.DataFrame(peer), on=["entity", "quarter_end"], how="left")
    comps["rel_rev_yoy_log"] = comps.rev_yoy_log - comps.peer_rev_yoy_log
    comps["rel_rev_qoq_log"] = comps.rev_qoq_log - comps.peer_rev_qoq_log
    comps.to_csv(S3 / "features_quarterly_comps.csv", index=False)
    print("monthly", len(monthly), "dbx quarterly", len(q), "comps quarterly", len(comps))


if __name__ == "__main__":
    build()

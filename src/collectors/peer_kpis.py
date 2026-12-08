"""Peer key business metrics from 10-Q / 10-K text: customers, large-customer tier, net retention.

Step 3b Part 1 (research/step3b_customer_plan.md). For Snowflake, MongoDB, Datadog, Elastic and
Confluent, lists every 10-Q and 10-K since IPO from the EDGAR submissions API (including the older
`files` pages), fetches each primary document and extracts, from the filing text:

- customers_total: total customer count
- customers_large: the company's large-customer tier count, with its threshold
- nrr: net revenue retention / dollar-based net retention / net expansion rate, with bound type
  (exact, floor "over/above/greater than/more than/exceeded", approx "approximately/about",
  ceiling "below/under/less than")

Each value is tied to the filing's period of report. The current-period statement is the main row;
the prior-year comparison stated in the same sentence/table row is kept as a separate row with
prior_year=True for cross-checks.

Raw snapshots (immutable, via save_raw): data/raw/edgar_kpi/<date>/
  submissions_<TICKER>[_<page>].json.gz  and  doc_<TICKER>_<accession>.json.gz (primary document HTML)

Date attribution: a value takes the date that follows it ("... customers as of October 31, 2017"), else
the nearest preceding date; "X and Y as of D1 and D2, respectively" is zipped in order; "as of each of
D1 and D2 ... above 130%" applies to both dates. Dates other than the period end and the year-ago date
are ignored. A statement with no date at all ("has consistently been over 120%") is used for the
current period only when no dated statement exists, and is flagged dated=False.

Choosing among repeated statements in one filing: counts take the most precise value within 2% of the
most common one (14,170 over a rounded 14,200); NRR floors take the tightest floor; otherwise the most
common value, preferring the bounded wording. Conflicts are printed for review.

"Low/mid/high-120s" and "between 120% and 125%" are stored as floor 120 with the phrase in bound_detail.

Outputs (data/processed/step3b/):
  peer_kpis.csv            long: ticker, period_end, form, accession, metric, threshold, value, bound,
                           bound_detail, prior_year, ref_date, dated, definition, quote (<=300 chars), source_url
  peer_kpis_quarterly.csv  wide: current-period values per ticker x period_end

Usage: uv run python -m src.collectors.peer_kpis [--fetch]
"""
import html as htmlmod
import os
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, RAW, ROOT, load_raw, save_raw, snapshot_dir

load_dotenv(ROOT / ".env")

SOURCE = "edgar_kpi"
COMPANIES = {"SNOW": "0001640147", "MDB": "0001441816", "DDOG": "0001561550", "ESTC": "0001707753",
             "CFLT": "0001699838"}
FORMS = {"10-Q", "10-K"}
SUB_URL = "https://data.sec.gov/submissions/{name}"
DOC_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"
OUT = PROCESSED / "step3b"
SLEEP = 0.3  # <= ~3 requests/second; another process shares the SEC limit


# ----------------------------------------------------------------------------- fetching

def _get(url: str) -> requests.Response:
    for attempt in range(5):
        r = requests.get(url, headers={"User-Agent": os.environ["SEC_USER_AGENT"]}, timeout=120)
        time.sleep(SLEEP)
        if r.status_code in (429, 500, 502, 503):
            time.sleep(3 * (attempt + 1))
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()


def _latest_dir() -> Path | None:
    base = RAW / SOURCE
    days = sorted(p for p in base.glob("*") if p.is_dir()) if base.exists() else []
    return days[-1] if days else None


def _filings_from(block: dict) -> list[dict]:
    keys = ["accessionNumber", "form", "reportDate", "filingDate", "primaryDocument"]
    return [dict(zip(keys, vals)) for vals in zip(*(block[k] for k in keys))]


def list_filings(ticker: str, d: Path) -> list[dict]:
    """10-Q/10-K filings for one company from saved submissions snapshots (all pages)."""
    main = load_raw(d / f"submissions_{ticker}.json.gz")["data"]
    rows = _filings_from(main["filings"]["recent"])
    for f in main["filings"].get("files", []):
        rows += _filings_from(load_raw(d / f"submissions_{ticker}_{f['name']}.gz")["data"])
    out = [r for r in rows if r["form"] in FORMS]
    for r in out:
        r["ticker"], r["cik"] = ticker, COMPANIES[ticker]
    return sorted(out, key=lambda r: r["reportDate"])


def doc_url(f: dict) -> str:
    return DOC_URL.format(cik=int(f["cik"]), acc=f["accessionNumber"].replace("-", ""), doc=f["primaryDocument"])


def fetch() -> Path:
    """Snapshot submissions (all pages) and every 10-Q/10-K primary document. Re-runs on the same day
    skip files that already exist (raw files are never overwritten)."""
    d = snapshot_dir(SOURCE)
    for t, cik in COMPANIES.items():
        p = d / f"submissions_{t}.json.gz"
        if not p.exists():
            url = SUB_URL.format(name=f"CIK{cik}.json")
            save_raw(p, url, _get(url).json())
        for f in load_raw(p)["data"]["filings"].get("files", []):
            pp = d / f"submissions_{t}_{f['name']}.gz"
            if not pp.exists():
                url = SUB_URL.format(name=f["name"])
                save_raw(pp, url, _get(url).json())
        for f in list_filings(t, d):
            dp = d / f"doc_{t}_{f['accessionNumber']}.json.gz"
            if dp.exists():
                continue
            url = doc_url(f)
            save_raw(dp, url, _get(url).text, params={k: f[k] for k in ("form", "reportDate", "filingDate")})
            print(f"saved {t} {f['form']} {f['reportDate']}", flush=True)
    return d


# ----------------------------------------------------------------------------- text

class _Text(HTMLParser):
    """HTML -> text. Block elements end a line; table cells are joined with ' | ' so a table row
    becomes one line. Hidden inline-XBRL header blocks (display:none) are skipped."""
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.hidden or (tag in ("div", "ix:header") and "display:none" in (a.get("style") or "").replace(" ", "")) \
                or tag == "ix:header":
            self.hidden += 1 if tag in ("div", "ix:header") else 0
            return
        if tag in ("td", "th"):
            self.out.append(" | ")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag in ("div", "ix:header"):
                self.hidden -= 1
            return
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.out.append(data)


def html_to_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    t = "".join(p.out).replace("\xa0", " ").replace("​", "")
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    lines = []
    for ln in t.split("\n"):
        ln = re.sub(r"(\s*\|\s*)+", " | ", ln).strip(" |")
        # join split "% " cells and "$ 1 " cells within table rows
        ln = re.sub(r"(\d)\s*\|\s*%", r"\1%", ln)
        ln = re.sub(r"\$\s*\|\s*", "$", ln)
        if ln.strip():
            lines.append(ln.strip())
    return "\n".join(lines)


# ----------------------------------------------------------------------------- parsing

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
MONTH_NUM = {m: i + 1 for i, m in enumerate(MONTHS.split("|"))}
# "October 31, 2019", "October 31, 2019 and 2018", "January 31, 2015, 2016 and 2017"
DATE = re.compile(rf"\b({MONTHS}) (\d{{1,2}}),? (\d{{4}})((?:(?:,|,? and) \d{{4}}\b(?! ?%))*)")
QUAL = (r"(?:slightly below|slightly above|well above|well over|just over|just under|over|more than|approximately"
        r"|about|nearly|almost|greater than|above|in excess of|below|under|less than|at least|exceeded|roughly)")
LMH = r"(?:in the )?(?:low|mid|high)[- ]?\d{2,3}%?(?:'|’)?s"
NUM = rf"(?:(?:{QUAL})\s+)?(?:\d{{1,3}}(?:,\d{{3}})+|\d+)(?:\.\d+)?"
NUMLIST = rf"{NUM}(?:(?:\s*,\s*|,?\s+and\s+){NUM})*"
PCT = rf"(?:{LMH}|between \d{{2,3}}%? and \d{{2,3}}%|(?:(?:{QUAL})\s+)?\d{{2,3}}(?:\.\d+)?\s?%)"
PCTLIST = rf"{PCT}(?:(?:\s*,\s*|,?\s+and\s+){PCT})*"

BOUND = {"over": "floor", "more than": "floor", "greater than": "floor", "above": "floor", "in excess of": "floor",
         "at least": "floor", "exceeded": "floor", "well above": "floor", "well over": "floor", "just over": "floor",
         "slightly above": "floor", "approximately": "approx", "about": "approx", "nearly": "approx",
         "almost": "approx", "roughly": "approx", "below": "ceiling", "under": "ceiling", "less than": "ceiling",
         "slightly below": "ceiling", "just under": "ceiling"}

VERB = r"(?:(?:was|of|remained|has been|had been|have been|continued to be|consistently|been|is|remains)\s+)*"
# Per company: anchor regexes. Each must contain a named group `vals` (a NUMLIST or PCTLIST).
# Large-tier patterns also carry `thr` (the threshold as written).
LARGE_SNOW = r"customers with (?:trailing 12-month )?product revenue (?:of )?greater than (?P<thr>\$1 million)"
SPECS = {
    "SNOW": {
        "customers_total": [rf"(?P<vals>{NUMLIST}) total customers",
                            rf"total customers (?:was|of) (?P<vals>{NUMLIST})"],
        "customers_large": [rf"(?P<vals>{NUMLIST}) (?:such )?{LARGE_SNOW}",
                            rf"{LARGE_SNOW}[^.]{{0,60}}? (?:was|of) (?P<vals>{NUMLIST})"],
        "nrr": [rf"net revenue retention rate {VERB}(?P<vals>{PCTLIST})"],
    },
    "MDB": {
        "customers_total": [rf"[Ww]e had (?P<vals>{NUMLIST}) customers(?! that were sold)(?! with)(?! who)"],
        "customers_large": [rf"customers with (?P<thr>\$100,000) or greater in ARR(?: and annualized MRR)? was (?P<vals>{NUMLIST})"],
        "nrr": [rf"net ARR expansion rate,?(?: which)?(?: was| has| had| remained| consistently| been| of| for each[^.%]{{0,40}}?)* (?P<vals>{PCTLIST})"],
    },
    "DDOG": {
        "customers_total": [rf"(?:[Ww]e had|base of) (?P<vals>{NUMLIST}) customers(?! with)"],
        "customers_large": [rf"(?P<vals>{NUMLIST}) customers with (?:an )?(?:annual run-rate revenue, or )?ARR,? of (?P<thr>\$100,000) or more"],
        "nrr": [rf"dollar-based net retention rate {VERB}(?P<vals>{PCTLIST})"],
    },
    "ESTC": {
        "customers_total": [rf"(?:[Ww]e had|customer base to) (?P<vals>{NUMLIST}) (?:subscription )?customers(?! who)(?! with)(?! spending)",
                            rf"(?:number of|total) (?:subscription )?customers was (?P<vals>{NUMLIST})",
                            rf"total number of customers has grown (?:from|to) {NUM} as of [A-Z][a-z]+ \d{{1,2}}, \d{{4}}"
                            rf"(?: to {NUM} as of [A-Z][a-z]+ \d{{1,2}}, \d{{4}})* to (?P<vals>{NUM}) as of"],
        "customers_large": [rf"customers (?:who|that) represented (?:greater than|more than|over) (?P<thr>\$100,000) in "
                            rf"(?:annual contract value|ACV)(?: \(“ACV”\))?,? was (?P<vals>{NUMLIST})"],
        "nrr": [rf"Net Expansion Rate {VERB}(?P<vals>{PCTLIST})"],
    },
    "CFLT": {
        "customers_total": [rf"[Ww]e had (?P<vals>{NUMLIST}) (?:total )?customers(?: and (?P<vals2>{NUMLIST}) customers)?"
                            r"(?![\w ,]{0,40}\$100,000)(?! with)"],
        "customers_large": [rf"(?P<vals>{NUMLIST}) (?:customers )?(?:and (?:{NUM}) customers )?with (?P<thr>\$100,000) or greater in ARR",
                            rf"(?P<vals>{NUMLIST}) customers and (?:{NUM}) customers with (?P<thr>\$100,000) or greater in ARR"],
        "nrr": [rf"(?:dollar-based )?(?:net retention rate|NRR)(?: \(“NRR”\))? {VERB}(?P<vals>{PCTLIST})"],
    },
}
THRESHOLD_BASIS = {"SNOW": "trailing 12-month product revenue", "MDB": "ARR", "DDOG": "ARR", "ESTC": "ACV",
                   "CFLT": "ARR"}
# Prior-year comparisons in the same sentence ("compared to over 2,600 customers as of ...").
PRIOR = re.compile(rf"(?:compared (?:to|with)|as compared to|up from|increasing from|an increase from|increased from)"
                   rf" (?P<vals>{NUMLIST})(?:\s+(?:such\s+)?(?:subscription\s+)?customers)?")
PAGEBREAK = re.compile(r"\n(?:\d{1,3}\n)?Table of Contents\n(?:\d{1,3}\n)?")


def sentences(text: str) -> list[str]:
    t = PAGEBREAK.sub(" ", text)
    t = re.sub(r"\s*\n\s*", " ", t)
    return [s.strip() for s in re.split(r"(?<=[.;])\s+(?=[A-Z“(•])", t) if s.strip()]


def parse_dates(s: str) -> list[tuple[int, int, list[pd.Timestamp]]]:
    """Date groups in a sentence: (start, end, [dates]); bare trailing years inherit month/day."""
    out = []
    for m in DATE.finditer(s):
        mon, day = MONTH_NUM[m.group(1)], int(m.group(2))
        years = [int(m.group(3))] + [int(y) for y in re.findall(r"\d{4}", m.group(4) or "")]
        ds = []
        for y in years:
            try:
                ds.append(pd.Timestamp(year=y, month=mon, day=day))
            except ValueError:
                pass
        out.append((m.start(), m.end(), ds))
    # merge "June 30, 2021 and June 30, 2020" / "December 31, 2020 and June 30, 2021" into one group
    merged = []
    for g in out:
        if merged and re.fullmatch(r",?\s*(?:and\s*)?", s[merged[-1][1]:g[0]]):
            merged[-1] = (merged[-1][0], g[1], merged[-1][2] + g[2])
        else:
            merged.append(g)
    return merged


def parse_value(tok: str) -> tuple[float, str, str]:
    """'over 4,900' -> (4900, 'floor', 'over'); 'in the low-120%'s' -> (120, 'floor', 'low-120s')."""
    tok = tok.strip()
    m = re.match(r"between (\d{2,3})%? and (\d{2,3})%", tok)
    if m:
        return float(m.group(1)), "floor", f"between {m.group(1)}% and {m.group(2)}%"
    m = re.match(r"(?:in the )?(low|mid|high)[- ]?(\d{2,3})", tok)
    if m:
        return float(m.group(2)), "floor", f"{m.group(1)}-{m.group(2)}s"
    m = re.match(rf"(?:({QUAL})\s+)?(\d[\d,]*(?:\.\d+)?)", tok)
    q = m.group(1)
    return float(m.group(2).replace(",", "")), BOUND.get(q, "exact") if q else "exact", q or ""


def split_list(vals: str, pct: bool) -> list[str]:
    pat = re.compile(PCT if pct else NUM)
    return [m.group(0) for m in pat.finditer(vals)]


def _assign(s: str, vstart: int, vend: int, n: int, dates) -> list[list[pd.Timestamp] | None]:
    """Dates for n values found at s[vstart:vend]."""
    if not dates:
        return [None] * n
    resp = "respectively" in s[vend:vend + 250] or "respectively" in s[max(0, vstart - 250):vstart]
    if n > 1 and resp:
        cands = [g for g in dates if len(g[2]) == n]
        if cands:
            g = min(cands, key=lambda g: min(abs(g[0] - vend), abs(g[1] - vstart)))
            return [[d] for d in g[2]]
    # a date phrase right after the value(s): "... customers as of October 31, 2017"
    after = [g for g in dates if g[0] >= vend and not re.search(r"\d", s[vend:g[0]]) and g[0] - vend < 110]
    if after:
        g = after[0]
    else:
        before = [g for g in dates if g[1] <= vstart]
        g = before[-1] if before else min(dates, key=lambda g: g[0] - vend)
    if n == 1:
        each = re.search(r"each of\s*$", s[max(0, g[0] - 12):g[0]])
        return [g[2] if each else g[2][:1]]
    return [[d] for d in g[2][:n]] + [None] * max(0, n - len(g[2]))


def _status(d, period_end: pd.Timestamp) -> str | None:
    if d is None:
        return None
    if abs((d - period_end).days) <= 6:
        return "current"
    if abs((d - (period_end - pd.DateOffset(years=1))).days) <= 6:
        return "prior"
    return None


def extract(ticker: str, text: str, period_end) -> list[dict]:
    """All candidate values in one filing for the current period and the year-ago period."""
    period_end = pd.Timestamp(period_end)
    rows = []
    for s in sentences(text):
        dates = parse_dates(s)
        hits = []
        for metric, pats in SPECS[ticker].items():
            for pat in pats:
                for m in re.finditer(pat, s, flags=re.I if metric == "nrr" else 0):
                    if metric == "nrr" and re.search(r"would|could|may|if ", s[max(0, m.start() - 40):m.end()]):
                        continue
                    hits.append((metric, m))
        metrics = {h[0] for h in hits}
        seen = set()
        for metric, m in hits:
            key = (metric, m.start("vals"))
            if key in seen:
                continue
            seen.add(key)
            groups = [("vals", m)]
            if "vals2" in m.re.groupindex and m.group("vals2"):
                groups.append(("vals2", m))
            toks, spans = [], []
            for g, mm in groups:
                for t in split_list(mm.group(g), metric == "nrr"):
                    toks.append(t)
                spans.append((mm.start(g), mm.end(g)))
            vstart, vend = spans[0][0], spans[-1][1]
            if metric != "nrr" and m.group("vals").strip().isdigit() and len(m.group("vals").strip()) == 4 \
                    and 1990 < int(m.group("vals").strip()) < 2100:
                continue  # a year, not a count
            assigned = _assign(s, vstart, vend, len(toks), dates)
            thr = m.groupdict().get("thr")
            if thr:
                cmp = ">=" if re.search(r"or (?:greater|more)", m.group(0)) else ">"
                thr = f"{cmp}{thr} {THRESHOLD_BASIS[ticker]}"
            defn = None
            if metric == "nrr":
                defn = re.split(r",? which\b|\s(?:was|of|has|had|have|continued|remained|remains|is|been|consistently)\b",
                                s[m.start():m.start("vals")].strip())[0].strip(" ,")
                if re.search(r"trailing 12-month\s*$", s[max(0, m.start() - 20):m.start()]):
                    defn = "trailing 12-month " + defn
            for tok, ds in zip(toks, assigned):
                val, bound, qual = parse_value(tok)
                for d in (ds or [None]):
                    st = _status(d, period_end) if d is not None else ("undated" if not dates else None)
                    if st:
                        rows.append(dict(metric=metric, value=val, bound=bound, bound_detail=qual, status=st,
                                         threshold=thr, definition=defn, quote=s, pos=vstart))
        # prior-year comparison clauses, only when the sentence is about a single count metric
        if len(metrics) == 1 and next(iter(metrics)) != "nrr":
            metric = next(iter(metrics))
            for m in PRIOR.finditer(s):
                if any(m.start("vals") == k[1] for k in seen):
                    continue
                toks = split_list(m.group("vals"), False)
                tail = s[m.end():m.end() + 60]
                if re.match(r"\s*in the same period of the prior year", tail):
                    assigned = [[period_end - pd.DateOffset(years=1)]] * len(toks)
                else:
                    assigned = _assign(s, m.start("vals"), m.end("vals"), len(toks), dates)
                for tok, ds in zip(toks, assigned):
                    val, bound, qual = parse_value(tok)
                    for d in (ds or []):
                        if _status(d, period_end) == "prior":
                            rows.append(dict(metric=metric, value=val, bound=bound, bound_detail=qual,
                                             status="prior", threshold=None, definition=None, quote=s,
                                             pos=m.start("vals")))
    return rows


# ----------------------------------------------------------------------------- selection and output

def _precision(v: float) -> int:
    """Higher = more precise (fewer trailing zeros): 14,170 beats 14,200."""
    n, z = int(v), 0
    while n and n % 10 == 0:
        n, z = n // 10, z + 1
    return -z


def choose(cands: list[dict], metric: str) -> tuple[dict | None, list[str]]:
    """Pick one value from the candidate statements for a filing x metric x period. Returns the chosen row
    and a list of notes on conflicts (printed for manual review)."""
    if not cands:
        return None, []
    vals = pd.Series([c["value"] for c in cands])
    mode = vals.mode().max()
    notes = []
    if metric == "nrr":
        floors = [c for c in cands if c["bound"] == "floor"]
        if floors and all(c["bound"] == "floor" for c in cands):
            pick_v = max(c["value"] for c in floors)  # tightest floor; every floor stated is true
        else:
            pick_v = mode
        same = [c for c in cands if c["value"] == pick_v]
        nonexact = [c for c in same if c["bound"] != "exact"]
        pick = (nonexact or same)[0]
    else:
        near = [c for c in cands if abs(c["value"] - mode) <= 0.02 * mode]
        pick = max(near, key=lambda c: (_precision(c["value"]), c["bound"] != "exact"))
    other = sorted({(c["value"], c["bound"]) for c in cands} - {(pick["value"], pick["bound"])})
    if other:
        notes.append(f"chose {pick['value']:g} {pick['bound']}; also stated {other}")
    return pick, notes


def _quote(r: dict, n: int = 300) -> str:
    s, p = r["quote"], r.get("pos") or 0
    if len(s) <= n:
        return s
    start = max(0, min(p - n // 2, len(s) - n))
    return ("…" if start else "") + s[start:start + n - 2].strip() + ("…" if start + n - 2 < len(s) else "")


def build(d: Path | None = None) -> pd.DataFrame:
    d = d or _latest_dir()
    out = []
    for t in COMPANIES:
        for f in list_filings(t, d):
            raw = load_raw(d / f"doc_{t}_{f['accessionNumber']}.json.gz")
            rows = extract(t, html_to_text(raw["data"]), f["reportDate"])
            for metric in ("customers_total", "customers_large", "nrr"):
                cur = [r for r in rows if r["metric"] == metric and r["status"] == "current"]
                dated = bool(cur)
                if not cur:  # statement without an explicit date ("has been over 120%"), current filing only
                    cur = [r for r in rows if r["metric"] == metric and r["status"] == "undated"]
                for prior, cands in ((False, cur), (True, [r for r in rows if r["metric"] == metric
                                                             and r["status"] == "prior"])):
                    pick, notes = choose(cands, metric)
                    for n in notes:
                        print(f"  note {t} {f['reportDate']} {metric}{' prior' if prior else ''}: {n}")
                    if pick is None:
                        if not prior:
                            print(f"  missing {t} {f['form']} {f['reportDate']} {metric}")
                        continue
                    thr = pick["threshold"] or next((c["threshold"] for c in cur if c["threshold"]), None)
                    out.append(dict(
                        ticker=t, period_end=f["reportDate"], form=f["form"], accession=f["accessionNumber"],
                        metric=metric, threshold=thr if metric == "customers_large" else None,
                        value=pick["value"], bound=pick["bound"], bound_detail=pick["bound_detail"],
                        prior_year=prior,
                        ref_date=(pd.Timestamp(f["reportDate"]) - pd.DateOffset(years=1 if prior else 0)).date().isoformat(),
                        dated=dated if not prior else True, definition=pick.get("definition"),
                        quote=_quote(pick), source_url=raw["source_url"]))
    return pd.DataFrame(out)


def wide(long: pd.DataFrame) -> pd.DataFrame:
    cur = long[~long.prior_year]
    rows = []
    for (t, pe), g in cur.groupby(["ticker", "period_end"], sort=True):
        get = lambda m: g[g.metric == m].iloc[0] if (g.metric == m).any() else None
        tot, lg, nrr = get("customers_total"), get("customers_large"), get("nrr")
        rows.append(dict(ticker=t, period_end=pe,
                         customers_total=None if tot is None else tot.value,
                         customers_total_bound=None if tot is None else tot.bound,
                         customers_large=None if lg is None else lg.value,
                         large_threshold=None if lg is None else lg.threshold,
                         nrr_value=None if nrr is None else nrr.value,
                         nrr_bound=None if nrr is None else nrr.bound,
                         nrr_bound_detail=None if nrr is None else nrr.bound_detail))
    return pd.DataFrame(rows)


def main() -> None:
    if "--fetch" in sys.argv:
        fetch()
    long = build()
    OUT.mkdir(parents=True, exist_ok=True)
    long.to_csv(OUT / "peer_kpis.csv", index=False)
    w = wide(long)
    w.to_csv(OUT / "peer_kpis_quarterly.csv", index=False)
    print(f"wrote {len(long)} rows to {OUT / 'peer_kpis.csv'} and {len(w)} rows to {OUT / 'peer_kpis_quarterly.csv'}")


if __name__ == "__main__":
    main()

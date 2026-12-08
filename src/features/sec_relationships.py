"""Step 3b Part 2: customer groups from SEC filings (research/step3b_customer_plan.md, Part 2).

Pre-registered rules, implemented as written:
- Source: the EDGAR full-text-search hits collected in Step 3 (data/raw/sec_mentions/). Each hit is one
  document (a filing's exhibits are separate hits). Each document is fetched from
  https://www.sec.gov/Archives/edgar/data/<cik>/<adsh no dashes>/<filename>, HTML is stripped to text,
  text is split into sentences, and every sentence containing a platform term (case-sensitive, terms as
  in src/collectors/sec_mentions.TERMS) is kept, capped at 600 characters (a window centred on the term).
- Raw: for each document the sentences containing any of the seven terms are saved, with source URL and
  retrieval time, to data/raw/sec_docs/<date>/<adsh>_<filename>.json.gz. Fetching is resumable: a
  document already saved under any date is not fetched again. PDF documents are not parsed (no PDF
  library in the project) and are listed as failures.
- Sentence label, rules checked in order, case-insensitive: competitor > customer > partner > other.
  Keywords are word-initial stems (e.g. "compet" matches "competitor", "rival" does not match "arrival").
- Filing label (entity x accession): customer if any sentence is customer; partner if any sentence is
  partner and none is customer; otherwise competitor_or_other.
- Groups by Databricks fiscal quarter, window = the four quarters ending t, company unit = CIK:
  active, new, retained, lapsed, returned; definitions 'customer' and 'relationship' (customer or partner).
- Primary definition: 'customer' unless Databricks averages < 10 active customer filers over the
  quarter ends 2023-04-30 .. 2026-10-31 (FY24-FY27), in which case 'relationship'.
- Classifier check: 60 customer-labelled sentences (seed 20261206) read by hand; if precision < 70% the
  customer label is renamed 'relationship'. Hand labels are kept in sec_customer_sample.csv
  (columns is_customer, reason) and are preserved when the sample is rebuilt.

Outputs (data/processed/step3b/): sec_sentences.csv.gz, sec_filing_labels.csv, sec_groups_quarterly.csv,
sec_groups_meta.json, sec_customer_sample.csv, sec_fetch_failures.csv.

Usage: uv run python -m src.features.sec_relationships [fetch|build]   (no argument: both)
"""
import html
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from dotenv import load_dotenv

from src.collectors.common import PROCESSED, RAW, ROOT, fiscal_quarter_end, load_raw, save_raw, snapshot_dir
from src.collectors.sec_mentions import SELF_CIKS, TERMS

load_dotenv(ROOT / ".env")

OUT = PROCESSED / "step3b"
TERM = {e: t.strip('"') for e, t in TERMS.items()}
ENTITIES = list(TERMS)
MAX_LEN = 600
SEED = 20261206
SAMPLE_N = 60
PRECISION_MIN = 0.70
PRIMARY_MIN = 10
PRIMARY_WINDOW = ("2023-04-30", "2026-10-31")
LAST_COMPLETE_QUARTER = "2026-10-31"  # hits run to 2026-11-30, so the quarter ending 2027-01-31 is partial
RATE = 2.0  # requests per second from this process (SEC limit is shared with another process)

# --------------------------------------------------------------------------- classifier

COMPETITOR = ["compet", "rival", "alternative to", "versus", "vs."]
CUSTOMER = ["we use", "we utilize", "we leverage", "we rely on", "we adopted", "we implemented", "we deployed",
            "we migrated", "subscription to", "license from", "licensed from", "vendor", "service provider",
            "third-party providers such as"]
CUSTOMER_RE = r"\bour\b.*\b(platform|data|infrastructure|stack|warehouse|lakehouse)\b.*\b(built|runs|hosted) on\b"
PARTNER = ["partner", "partnership", "alliance", "integrat", "certified", "available on", "marketplace",
           "connector", "invest"]


def _rx(words):
    return re.compile("|".join(r"\b" + re.escape(w) for w in words), re.I)


RX_COMPETITOR, RX_CUSTOMER, RX_PARTNER = _rx(COMPETITOR), _rx(CUSTOMER), _rx(PARTNER)
RX_CUSTOMER_OUR = re.compile(CUSTOMER_RE, re.I)


def classify_sentence(s: str) -> str:
    if RX_COMPETITOR.search(s):
        return "competitor"
    if RX_CUSTOMER.search(s) or RX_CUSTOMER_OUR.search(s):
        return "customer"
    if RX_PARTNER.search(s):
        return "partner"
    return "other"


def filing_label(sentence_labels) -> str:
    labels = set(sentence_labels)
    if "customer" in labels:
        return "customer"
    if "partner" in labels:
        return "partner"
    return "competitor_or_other"


# --------------------------------------------------------------------------- text extraction

BLOCK = re.compile(r"<\s*/?\s*(p|div|br|tr|td|th|li|ul|ol|table|h[1-6]|title|center|pre|font\s+size)\b[^>]*>", re.I)
DROP = re.compile(r"<(script|style|ix:header)\b.*?</\1\s*>|<!--.*?-->", re.I | re.S)
TAG = re.compile(r"<[^>]+>", re.S)
ABBREV = re.compile(r"(\b(vs|inc|corp|co|ltd|no|nos|mr|mrs|ms|dr|st|jr|sr|u\.s|e\.g|i\.e|etc|approx|fig|l\.p|n\.a)\.|\b[A-Z]\.)$",
                    re.I)
SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“‘(\[•])")


def html_to_blocks(raw: str) -> list[str]:
    t = DROP.sub(" ", raw)
    t = BLOCK.sub("\x00", t)
    t = TAG.sub(" ", t)
    t = html.unescape(t).replace("\xa0", " ").replace("​", " ")
    t = re.sub(r"[ \t\r\n\f\v]+", " ", t)
    pieces = [b.strip() for b in t.split("\x00") if b.strip()]
    # Many filings lay out one printed line per <div>; re-join a line wrap (previous piece does not end a
    # sentence and is long like a text line, or the next piece starts in lower case). Short unpunctuated
    # pieces followed by a capital (headings, table cells) stay separate.
    blocks = []
    for b in pieces:
        if blocks and not re.search(r"[.!?:;]['\"”’)]?$", blocks[-1]) and (len(blocks[-1]) > 60 or b[0].islower()):
            blocks[-1] = blocks[-1] + " " + b
        else:
            blocks.append(b)
    return blocks


def split_sentences(block: str) -> list[str]:
    parts, out = SPLIT.split(block), []
    for p in parts:
        if out and ABBREV.search(out[-1]):
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return out


def cap(sentence: str, term: str) -> str:
    if len(sentence) <= MAX_LEN:
        return sentence
    i = sentence.find(term)
    start = max(0, min(i + len(term) // 2 - MAX_LEN // 2, len(sentence) - MAX_LEN))
    return sentence[start:start + MAX_LEN]


def term_sentences(raw_html: str, terms) -> list[str]:
    """Every sentence containing any of `terms` (case-sensitive), each capped around its first term."""
    out = []
    for b in html_to_blocks(raw_html):
        if not any(t in b for t in terms):
            continue
        for s in split_sentences(b):
            hit = next((t for t in terms if t in s), None)
            if hit:
                out.append(cap(s, hit))
    return out


# --------------------------------------------------------------------------- fetch

def documents() -> pd.DataFrame:
    """One row per (entity, document) hit, from the Step 3 raw search snapshots."""
    rows = []
    for f in sorted((RAW / "sec_mentions").glob("*/*.json.gz")):
        ent = f.name.split("_")[0]
        for h in load_raw(f)["data"]["hits"]:
            adsh, fname = h["_id"].split(":", 1)
            rows.append({"entity": ent, "adsh": adsh, "filename": fname, "file_date": h["file_date"],
                         "form": h["form"], "ciks": list(h["ciks"] or []), "names": list(h.get("display_names") or [])})
    return pd.DataFrame(rows).drop_duplicates(["entity", "adsh", "filename"]).reset_index(drop=True)


def raw_name(adsh: str, fname: str) -> str:
    return f"{adsh}_{re.sub(r'[^A-Za-z0-9._-]', '_', fname)}.json.gz"


def doc_url(cik: str, adsh: str, fname: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace('-', '')}/{fname}"


class _Limiter:
    def __init__(self, rate):
        self.gap, self.lock, self.next = 1.0 / rate, threading.Lock(), 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        time.sleep(max(0.0, t - now))


def fetch() -> None:
    docs = documents().drop_duplicates(["adsh", "filename"])
    have = {p.name for p in (RAW / "sec_docs").glob("*/*.json.gz")} if (RAW / "sec_docs").exists() else set()
    todo = docs[~docs.apply(lambda r: raw_name(r.adsh, r.filename) in have, axis=1)]
    print(f"{len(docs)} documents, {len(docs) - len(todo)} already saved, {len(todo)} to fetch", flush=True)
    out = snapshot_dir("sec_docs")
    lim, sess = _Limiter(RATE), requests.Session()
    headers = {"User-Agent": os.environ["SEC_USER_AGENT"]}
    terms = list(TERM.values())
    failures, lock, done = [], threading.Lock(), [0]

    def one(r):
        if r.filename.lower().endswith(".pdf"):
            return {"adsh": r.adsh, "filename": r.filename, "error": "pdf not parsed"}
        err = "no cik"
        for cik in r.ciks:
            url = doc_url(cik, r.adsh, r.filename)
            for attempt in range(4):
                lim.wait()
                try:
                    resp = sess.get(url, headers=headers, timeout=120)
                except requests.RequestException as e:
                    err = f"{type(e).__name__}"
                    time.sleep(2 * (attempt + 1))
                    continue
                if resp.status_code in (429, 500, 502, 503, 504):
                    err = f"http {resp.status_code}"
                    time.sleep(5 * (attempt + 1))
                    continue
                break
            else:
                continue
            if resp.status_code == 404:
                err = "http 404"
                continue
            if resp.status_code != 200:
                err = f"http {resp.status_code}"
                continue
            text = resp.content.decode(resp.encoding or "utf-8", errors="replace")
            data = {"adsh": r.adsh, "filename": r.filename, "cik": cik, "n_chars": len(text),
                    "sentences": term_sentences(text, terms)}
            save_raw(out / raw_name(r.adsh, r.filename), url, data, {"terms": terms, "max_len": MAX_LEN})
            return None
        return {"adsh": r.adsh, "filename": r.filename, "error": err}

    def run(r):
        res = one(r)
        with lock:
            done[0] += 1
            if res:
                failures.append(res)
            if done[0] % 100 == 0:
                print(f"{done[0]}/{len(todo)} fetched, {len(failures)} failed", flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(run, todo.itertuples()))
    OUT.mkdir(parents=True, exist_ok=True)
    prev = OUT / "sec_fetch_failures.csv"
    pd.DataFrame(failures, columns=["adsh", "filename", "error"]).to_csv(prev, index=False)
    print(f"fetch done: {len(todo) - len(failures)} saved, {len(failures)} failed", flush=True)


# --------------------------------------------------------------------------- groups

def quarter_ends(first, last) -> list[pd.Timestamp]:
    q, out = fiscal_quarter_end(first), []
    while q <= pd.Timestamp(last):
        out.append(q)
        q = (q + pd.offsets.MonthEnd(3))
    return out


def groups(filings: pd.DataFrame, quarters: list) -> pd.DataFrame:
    """filings: columns cik, quarter_end (qualifying filings of one entity under one definition).

    Index i of `quarters` is fiscal quarter t; window(t) = quarters t-3..t.
    """
    qi = {q: i for i, q in enumerate(quarters)}
    by_cik = {}
    for cik, q in zip(filings.cik, filings.quarter_end):
        if q in qi:
            by_cik.setdefault(cik, set()).add(qi[q])

    def active(i):
        return {c for c, s in by_cik.items() if any(i - 3 <= k <= i for k in s)}

    act = [active(i) for i in range(len(quarters))]
    rows = []
    for i, q in enumerate(quarters):
        a, prev = act[i], (act[i - 4] if i >= 4 else set())
        new = {c for c in a if min(by_cik[c]) >= i - 3}
        retained = a & prev
        returned = a - prev - new
        rows.append({"quarter_end": q.date(), "active": len(a), "new": len(new), "retained": len(retained),
                     "lapsed": len(prev - a), "returned": len(returned),
                     "retention_rate": len(retained) / len(prev) if prev else float("nan")})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- build

def load_sentences(docs: pd.DataFrame) -> tuple[pd.DataFrame, set]:
    saved = {}
    for p in sorted((RAW / "sec_docs").glob("*/*.json.gz")):
        saved[p.name] = load_raw(p)["data"]["sentences"]
    rows, fetched = [], set()
    for r in docs.itertuples():
        key = raw_name(r.adsh, r.filename)
        if key not in saved:
            continue
        fetched.add((r.adsh, r.filename))
        term = TERM[r.entity]
        for s in saved[key]:
            if term in s:
                rows.append({"entity": r.entity, "adsh": r.adsh, "filename": r.filename, "sentence": s})
    return pd.DataFrame(rows), fetched


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    docs = documents()
    sents, fetched = load_sentences(docs)
    sents = sents.drop_duplicates(["entity", "adsh", "sentence"])
    sents["label"] = sents.sentence.map(classify_sentence)

    # filing x company rows (self CIKs excluded, as in Step 3)
    fil = []
    for r in docs.itertuples():
        for i, cik in enumerate(r.ciks):
            if cik not in SELF_CIKS[r.entity]:
                fil.append({"entity": r.entity, "adsh": r.adsh, "cik": cik, "file_date": r.file_date, "form": r.form,
                            "company": r.names[i] if i < len(r.names) else ""})
    fil = pd.DataFrame(fil).drop_duplicates(["entity", "adsh", "cik"])

    out_s = sents.merge(fil, on=["entity", "adsh"])[
        ["entity", "cik", "company", "adsh", "file_date", "form", "sentence", "label"]]
    out_s.sort_values(["entity", "file_date", "adsh", "cik"]).to_csv(OUT / "sec_sentences.csv.gz", index=False)

    # filing labels
    lab = sents.groupby(["entity", "adsh"]).label.apply(filing_label).rename("filing_label").reset_index()
    nsent = sents.groupby(["entity", "adsh"]).size().rename("n_sentences").reset_index()
    docs_f = docs.assign(fetched=[(a, f) in fetched for a, f in zip(docs.adsh, docs.filename)])
    ndoc = docs_f.groupby(["entity", "adsh"]).agg(n_docs=("filename", "size"), n_docs_fetched=("fetched", "sum")).reset_index()
    fl = fil.merge(ndoc, on=["entity", "adsh"], how="left").merge(lab, on=["entity", "adsh"], how="left") \
            .merge(nsent, on=["entity", "adsh"], how="left")
    fl["n_sentences"] = fl.n_sentences.fillna(0).astype(int)
    fl["filing_label"] = fl.filing_label.fillna("competitor_or_other")
    fl = fl.sort_values(["entity", "file_date", "adsh", "cik"])
    fl.to_csv(OUT / "sec_filing_labels.csv", index=False)

    # groups
    fl["quarter_end"] = pd.to_datetime(fl.file_date).map(fiscal_quarter_end)
    quarters = quarter_ends(fl.file_date.min(), LAST_COMPLETE_QUARTER)
    qual = {"customer": {"customer"}, "relationship": {"customer", "partner"}}
    parts = []
    for d, labels in qual.items():
        for ent in ENTITIES:
            g = groups(fl[(fl.entity == ent) & fl.filing_label.isin(labels)], quarters)
            parts.append(g.assign(entity=ent, definition=d))
    gq = pd.concat(parts)
    for m in ("new", "active"):
        tot = gq.groupby(["quarter_end", "definition"])[m].transform("sum")
        gq[f"{m}_share"] = (gq[m] / tot).where(tot > 0)
    cols = ["entity", "quarter_end", "definition", "active", "new", "retained", "lapsed", "returned",
            "retention_rate", "new_share", "active_share"]
    gq[cols].sort_values(["definition", "entity", "quarter_end"]).to_csv(OUT / "sec_groups_quarterly.csv", index=False)

    # primary definition rule
    lo, hi = (pd.Timestamp(x).date() for x in PRIMARY_WINDOW)
    w = gq[(gq.entity == "DBX") & (gq.definition == "customer") & (gq.quarter_end >= lo) & (gq.quarter_end <= hi)]
    avg = float(w.active.mean())
    primary = "customer" if avg >= PRIMARY_MIN else "relationship"

    # classifier check sample (hand labels preserved across rebuilds)
    cust = out_s[out_s.label == "customer"].drop_duplicates(["entity", "adsh", "sentence"])
    sample = cust.sample(SAMPLE_N, random_state=SEED)[["entity", "company", "adsh", "file_date", "form", "sentence"]]
    sp = OUT / "sec_customer_sample.csv"
    if sp.exists():
        old = pd.read_csv(sp, dtype=str)
        if {"is_customer", "reason"} <= set(old.columns):
            sample = sample.merge(old[["entity", "adsh", "sentence", "is_customer", "reason"]],
                                  on=["entity", "adsh", "sentence"], how="left")
    for c in ("is_customer", "reason"):
        if c not in sample:
            sample[c] = ""
    sample.to_csv(sp, index=False)
    checked = sample.is_customer.fillna("").str.lower().isin(["yes", "no"])
    precision = float((sample.is_customer.str.lower() == "yes").sum() / checked.sum()) if checked.all() else None
    label_final = None if precision is None else ("customer" if precision >= PRECISION_MIN else "relationship")

    fails = pd.read_csv(OUT / "sec_fetch_failures.csv") if (OUT / "sec_fetch_failures.csv").exists() else pd.DataFrame()
    udocs = docs.drop_duplicates(["adsh", "filename"])
    meta = {
        "documents_total": int(len(udocs)), "documents_fetched": int(len(fetched)),
        "documents_failed": int(len(udocs) - len(fetched)),
        "failure_reasons": fails.error.value_counts().to_dict() if len(fails) else {},
        "primary_rule": f"DBX mean active 'customer' filers over quarter ends {PRIMARY_WINDOW[0]}..{PRIMARY_WINDOW[1]}"
                        f" < {PRIMARY_MIN} -> relationship",
        "dbx_mean_active_customer_fy24_fy27": round(avg, 3), "primary_definition": primary,
        "hand_check": {"n": SAMPLE_N, "seed": SEED, "n_checked": int(checked.sum()), "precision": precision,
                       "threshold": PRECISION_MIN, "customer_label_reported_as": label_final},
        "last_complete_quarter": LAST_COMPLETE_QUARTER,
    }
    (OUT / "sec_groups_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("fetch", "all"):
        fetch()
    if step in ("build", "all"):
        build()

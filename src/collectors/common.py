"""Shared helpers for collectors: raw snapshots with provenance, and fiscal-quarter alignment.

Every raw file is a gzipped JSON object:
    {"source_url": ..., "params": {...}, "retrieved_at": ISO-8601 UTC, "data": <response>}
written once under data/raw/<source>/<YYYY-MM-DD>/ and never edited afterwards.
Email addresses are replaced with "[email]" before writing (commit messages and job posts carry
third parties' addresses, which the analysis never needs).
"""
import gzip
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def redact(obj):
    """Replace email addresses in every string inside a JSON-like object (not in serialized text,
    where a match could swallow part of an escape sequence)."""
    if isinstance(obj, str):
        return EMAIL.sub("[email]", obj)
    if isinstance(obj, list):
        return [redact(x) for x in obj]
    if isinstance(obj, dict):
        return {k: redact(v) for k, v in obj.items()}
    return obj


def snapshot_dir(source: str, day: str | None = None) -> Path:
    d = RAW / source / (day or date.today().isoformat())
    d.mkdir(parents=True, exist_ok=True)
    return d


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_raw(path: Path, source_url: str, data, params: dict | None = None) -> dict:
    """Write one raw snapshot. Refuses to overwrite: raw files are immutable."""
    if path.exists():
        raise FileExistsError(f"raw snapshot exists, not overwriting: {path}")
    payload = {"source_url": source_url, "params": params or {}, "retrieved_at": now_utc(), "data": redact(data)}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(payload).encode()))
    return payload


def load_raw(path: Path) -> dict:
    return json.loads(gzip.decompress(path.read_bytes()))


def fiscal_quarter(ts) -> str:
    """Databricks fiscal quarter label for a date. FY ends Jan 31: Feb-Apr = Q1 ... Nov-Jan = Q4.

    FY is named for the calendar year in which it ends (Feb 2026 - Jan 2027 = FY27).
    """
    ts = pd.Timestamp(ts)
    fy = ts.year + 1 if ts.month >= 2 else ts.year
    q = {2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 2, 8: 3, 9: 3, 10: 3, 11: 4, 12: 4, 1: 4}[ts.month]
    return f"Q{q} FY{fy % 100:02d}"


def fiscal_quarter_end(ts) -> pd.Timestamp:
    ts = pd.Timestamp(ts)
    m = {2: 4, 3: 4, 4: 4, 5: 7, 6: 7, 7: 7, 8: 10, 9: 10, 10: 10, 11: 1, 12: 1, 1: 1}[ts.month]
    y = ts.year + 1 if ts.month in (11, 12) else ts.year
    return pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)

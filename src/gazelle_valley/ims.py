"""
Download 10-minute rain for Givat Ram (IMS station 22) and append it to the gauge file.

Same method as the manual procedure:
  * Times are converted to winter time, a fixed GMT+2 (the API returns local time with
    +02:00 / +03:00, so the offset is used to get back to UTC first).
  * Only rows after the last row already in the file are appended, in order.
  * Existing rows are never modified; a dated backup is made first.
  * Where the download overlaps the existing file, the values must agree, otherwise
    nothing is written.

The API token is read from the IMS_API_TOKEN environment variable, or else from the file
<DATA_ROOT>/ims_token.txt (outside the repo; never commit it).

Usage:
    python -m gazelle_valley.ims [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from gazelle_valley import config as cfg

API_BASE = "https://api.ims.gov.il/v1/envista/stations"
STATION_ID = 22          # JERUSALEM GIVAT RAM, 10-minute rain
CHANNEL_ID = 1           # "Rain"
WINTER = timezone(timedelta(hours=2))
CHUNK_DAYS = 10


def get_token() -> str:
    """Token from IMS_API_TOKEN, else from DATA_ROOT/ims_token.txt."""
    token = os.environ.get("IMS_API_TOKEN")
    f = cfg.DATA_ROOT / "ims_token.txt"
    if not token and f.exists():
        token = f.read_text(encoding="utf-8").strip()
    if not token:
        raise RuntimeError(f"Set IMS_API_TOKEN or put the token in {f}")
    return token


def _get_json(url: str, token: str, retries: int = 8) -> dict:
    """GET and parse JSON. An empty body means "no data"; transient errors are retried."""
    req = urllib.request.Request(url, headers={"Authorization": f"ApiToken {token}"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            return json.loads(body) if body.strip() else {"data": []}
        except (urllib.error.URLError, json.JSONDecodeError):
            if attempt == retries - 1:
                raise
            time.sleep(3 * (attempt + 1))


def parse_records(payload: dict) -> pd.DataFrame:
    """API payload -> DataFrame(timestamp in GMT+2, rain_mm, valid)."""
    rows = []
    for rec in payload.get("data", []):
        ch = next((c for c in rec["channels"] if c["id"] == CHANNEL_ID), None)
        if ch is None or ch["value"] is None:
            continue
        t = datetime.fromisoformat(rec["datetime"]).astimezone(WINTER).replace(tzinfo=None)
        rows.append((t, float(ch["value"]), bool(ch.get("valid", True))))
    df = pd.DataFrame(rows, columns=["timestamp", "rain_mm", "valid"])
    return df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)


def fetch_rain(start: date, end: date, token: str | None = None) -> pd.DataFrame:
    """Fetch [start, end] (inclusive days) in chunks; returns GMT+2 timestamps."""
    token = token or get_token()
    parts, d0 = [], start
    while d0 <= end:
        d1 = min(d0 + timedelta(days=CHUNK_DAYS - 1), end)
        url = (f"{API_BASE}/{STATION_ID}/data/{CHANNEL_ID}"
               f"?from={d0:%Y/%m/%d}&to={d1 + timedelta(days=1):%Y/%m/%d}")
        parts.append(parse_records(_get_json(url, token)))
        d0 = d1 + timedelta(days=1)
        time.sleep(0.5)       # be gentle with the API
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["timestamp", "rain_mm", "valid"])
    return df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)


def _read_existing(path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    df["timestamp"] = pd.to_datetime(df["Date Time"], format="%d/%m/%Y %H:%M")
    return df.rename(columns={"Rain (mm)": "rain_mm"})[["timestamp", "rain_mm"]]


def append_new(new: pd.DataFrame, path, dry_run: bool = False) -> dict:
    """Append rows of `new` (timestamp, rain_mm, valid) that are after the file's last row."""
    path = Path(path)
    existing = _read_existing(path)
    last = existing["timestamp"].max()

    overlap = new.merge(existing, on="timestamp", suffixes=("_new", "_old"))
    mismatches = int((~np.isclose(overlap["rain_mm_new"], overlap["rain_mm_old"])).sum())
    fresh = new[new["timestamp"] > last]
    steps = fresh["timestamp"].diff().dt.total_seconds().dropna()

    s = {
        "existing_last": last,
        "download_first": new["timestamp"].min() if len(new) else None,
        "download_last": new["timestamp"].max() if len(new) else None,
        "overlap_rows": len(overlap),
        "overlap_mismatches": mismatches,
        "rows_to_append": len(fresh),
        "rows_flagged_invalid": int((~fresh["valid"]).sum()) if len(fresh) else 0,
        "irregular_steps": int((steps != 600).sum()),
        "rain_mm_total_new": round(float(fresh["rain_mm"].sum()), 1) if len(fresh) else 0.0,
        "backup": None, "written": False,
    }
    if len(overlap) == 0:
        s["warning"] = "no overlap with the existing file: cannot verify time alignment; nothing written"
        return s
    if mismatches:
        s["warning"] = f"{mismatches} overlapping rows differ from the existing file; nothing written"
        return s
    if dry_run or fresh.empty:
        return s

    backup = path.with_name(f"{path.stem}.backup_{datetime.now():%Y%m%d_%H%M%S}{path.suffix}")
    shutil.copy2(path, backup)
    out = pd.DataFrame({
        "Date Time": fresh["timestamp"].dt.strftime("%d/%m/%Y %H:%M"),
        "Rain (mm)": [f"{v:g}" for v in fresh["rain_mm"]],
    })
    with open(path, "a", encoding="utf-8", newline="") as f:
        out.to_csv(f, header=False, index=False, lineterminator="\r\n")
    s.update(backup=str(backup), written=True)
    return s


def write_new_file(df: pd.DataFrame, path, first: str | pd.Timestamp | None = None) -> Path:
    """Write a complete gauge file (same layout as the manual files). Refuses to overwrite."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    if first is not None:
        df = df[df["timestamp"] >= pd.Timestamp(first)]
    out = pd.DataFrame({
        "Date Time": df["timestamp"].dt.strftime("%d/%m/%Y %H:%M"),
        "Rain (mm)": [f"{v:g}" for v in df["rain_mm"]],
    })
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        out.to_csv(f, index=False, lineterminator="\r\n")
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", help="YYYY-MM-DD (default: one day before the file's last row)")
    ap.add_argument("--end", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--file", default=str(cfg.RAM_RAW_CSV), help="gauge file to append to")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    last = _read_existing(a.file)["timestamp"].max()
    start = date.fromisoformat(a.start) if a.start else (last - timedelta(days=1)).date()
    end = date.fromisoformat(a.end) if a.end else date.today()
    for k, v in append_new(fetch_rain(start, end), a.file, a.dry_run).items():
        print(f"{k:24s} {v}")


if __name__ == "__main__":
    main()

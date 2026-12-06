"""
Append a new YAMMA "Stream History Report" (water level, cm) to the discharge file.

This replaces the manual Excel steps of the original procedure:

  1. Take the UTC timestamp and add a fixed 2 hours (winter time, GMT+2, no DST).
  2. Date column  -> dd/mm/yyyy,  time column -> hh:mm:ss.
  3. Level (m)    = MAX(level_cm / 100, 0)
  4. Discharge    = MAX(0, 2.6328*h^4 - 11.247*h^3 + 16.505*h^2 + 1.2612*h - 0.0451),
                    with h = Level (m)   (rating curve, folder "עקום כיול").

Only rows newer than the last row already in the discharge file are appended,
in chronological order. Existing rows are never modified.

Usage:
    python -m gazelle_valley.ingest REPORT.csv [--dry-run]
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from gazelle_valley import config as cfg

UTC_TO_LOCAL = pd.Timedelta(hours=2)          # fixed GMT+2, as in the original method
DISCHARGE_COLUMNS = ["Date", "Time", "Level (cm)", "Level (m)", "Computed Discharge(m³/s)"]

# Rating curve (from the calibration workbook) — do not change without re-deriving it.
RATING_COEFFS = (2.6328, -11.247, 16.505, 1.2612, -0.0451)   # h^4 … h^0


def rating_curve(level_m):
    """Discharge (m³/s) from water level (m); negative results are set to 0."""
    a4, a3, a2, a1, a0 = RATING_COEFFS
    h = np.asarray(level_m, dtype=float)
    return np.maximum(0.0, a4 * h**4 + a3 * h**3 + a2 * h**2 + a1 * h + a0)


def read_report(path) -> pd.DataFrame:
    """Read a YAMMA history report; return columns timestamp (GMT+2) and level_cm."""
    path = Path(path)
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    header = next((i for i, ln in enumerate(lines) if ln.startswith('"Datetime"')), None)
    if header is None:
        raise ValueError(f"{path.name}: no header row starting with \"Datetime\" was found")

    df = pd.read_csv(path, skiprows=header, encoding="utf-8-sig")
    utc_col = next(c for c in df.columns if "UTC" in c)
    level_col = df.columns[-1]
    if "(cm)" not in level_col:
        raise ValueError(f"Last column is '{level_col}', expected a level in cm")

    out = pd.DataFrame({
        "timestamp": pd.to_datetime(df[utc_col].str.rstrip("Z")) + UTC_TO_LOCAL,
        "level_cm": pd.to_numeric(df[level_col], errors="coerce"),
    })
    out = out.dropna()
    # Sorting matters: at the autumn clock change the portal interleaves two hours.
    out = out.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)
    return out


def to_discharge_rows(report: pd.DataFrame) -> pd.DataFrame:
    """Convert a parsed report to rows in the layout of the discharge file."""
    level_m = np.round(np.maximum(report["level_cm"].to_numpy() / 100.0, 0.0), 12)
    return pd.DataFrame({
        "Date": report["timestamp"].dt.strftime("%d/%m/%Y"),
        "Time": report["timestamp"].dt.strftime("%H:%M:%S"),
        "Level (cm)": report["level_cm"].to_numpy(),
        "Level (m)": level_m,
        "Computed Discharge(m³/s)": rating_curve(level_m),
    })


def _read_existing_times(discharge_csv) -> pd.Series:
    ex = pd.read_csv(discharge_csv, usecols=["Date", "Time", "Level (cm)"], encoding="utf-8-sig")
    ts = pd.to_datetime(ex["Date"] + " " + ex["Time"], format="%d/%m/%Y %H:%M:%S")
    return pd.DataFrame({"timestamp": ts, "level_cm": ex["Level (cm)"]})


def append_report(report_csv, discharge_csv=None, dry_run: bool = False) -> dict:
    """
    Append the new part of `report_csv` to `discharge_csv`. Returns a summary dict.
    A dated backup of the discharge file is made first.
    """
    discharge_csv = Path(discharge_csv or cfg.DISCHARGE_RAW_CSV)
    report = read_report(report_csv)
    existing = _read_existing_times(discharge_csv)
    last = existing["timestamp"].max()

    # Safety check: where the two files overlap, the levels must agree.
    overlap = report.merge(existing, on="timestamp", suffixes=("_new", "_old"))
    mismatches = int((~np.isclose(overlap["level_cm_new"], overlap["level_cm_old"])).sum())

    new_rows = report[report["timestamp"] > last]
    summary = {
        "existing_last": last,
        "report_first": report["timestamp"].min(),
        "report_last": report["timestamp"].max(),
        "overlap_rows": len(overlap),
        "overlap_mismatches": mismatches,
        "rows_to_append": len(new_rows),
        "gap_before_new_hours": (
            (new_rows["timestamp"].min() - last).total_seconds() / 3600 if len(new_rows) else None
        ),
        "backup": None,
        "written": False,
    }
    if report["timestamp"].min() > last + pd.Timedelta(minutes=10):
        summary["warning"] = "report starts after the last existing row: there is a gap in the data"
    if mismatches:
        summary["warning"] = f"{mismatches} overlapping rows differ from the existing file; nothing written"
        return summary
    if dry_run or new_rows.empty:
        return summary

    backup = discharge_csv.with_name(
        f"{discharge_csv.stem}.backup_{datetime.now():%Y%m%d_%H%M%S}{discharge_csv.suffix}"
    )
    shutil.copy2(discharge_csv, backup)
    rows = to_discharge_rows(new_rows)
    # Append only (same encoding / CRLF line endings as the existing file).
    with open(discharge_csv, "a", encoding="utf-8", newline="") as f:
        rows.to_csv(f, header=False, index=False, lineterminator="\r\n")
    summary.update(backup=str(backup), written=True)
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report_csv")
    ap.add_argument("--discharge-csv", default=None)
    ap.add_argument("--dry-run", action="store_true", help="check only, write nothing")
    args = ap.parse_args(argv)
    for k, v in append_report(args.report_csv, args.discharge_csv, args.dry_run).items():
        print(f"{k:24s} {v}")


if __name__ == "__main__":
    main()

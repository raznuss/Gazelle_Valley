import numpy as np
import pandas as pd

from gazelle_valley.discharge import load_discharge
from gazelle_valley.ingest import (
    append_report, rating_curve, read_report, to_discharge_rows,
)

HEADER = '''"Time Zone","Asia/Jerusalem"

"Site Name","Stream Name"
"Emek Hatsvaim","Level (Ra)"

"Datetime","Datetime(UTC)","Date","Time","Emek Hatsvaim / Level (Ra)(cm)"
'''


def _report(tmp_path, rows, name="report.csv"):
    body = "".join(f'"x","{utc}Z","d","t","{cm}"\n' for utc, cm in rows)
    p = tmp_path / name
    p.write_text(HEADER + body, encoding="utf-8-sig")
    return p


def _discharge_file(tmp_path, rows):
    lines = ["Date,Time,Level (cm),Level (m),Computed Discharge(m³/s)"]
    for ts, cm in rows:
        t = pd.Timestamp(ts)
        lm = round(max(cm / 100, 0), 12)
        lines.append(f"{t:%d/%m/%Y},{t:%H:%M:%S},{cm},{lm},{float(rating_curve(lm))}")
    p = tmp_path / "discharge.csv"
    p.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8-sig"))
    return p


def test_rating_curve_matches_excel_formula_and_clips_at_zero():
    h = 0.5
    expected = 2.6328 * h**4 - 11.247 * h**3 + 16.505 * h**2 + 1.2612 * h - 0.0451
    assert np.isclose(rating_curve(h), expected)
    assert rating_curve(0.0) == 0.0          # formula gives -0.0451 -> clipped


def test_utc_plus_two_hours_and_negative_level_clipped(tmp_path):
    rep = read_report(_report(tmp_path, [("2026-07-01 10:00:00", 5.0), ("2026-07-01 10:05:00", -0.3)]))
    rows = to_discharge_rows(rep)
    assert rows.Date[0] == "01/07/2026" and rows.Time[0] == "12:00:00"   # no DST: always +2 h
    assert rows["Level (m)"][1] == 0.0 and rows["Computed Discharge(m³/s)"][1] == 0.0


def test_interleaved_clock_change_rows_are_sorted(tmp_path):
    rows = [("2026-10-24 22:00:00", 1.5), ("2026-10-24 23:00:00", 1.9), ("2026-10-24 22:05:00", 1.6)]
    rep = read_report(_report(tmp_path, rows))
    assert rep.timestamp.is_monotonic_increasing and len(rep) == 3


def test_append_only_new_rows_and_keeps_existing_bytes(tmp_path):
    dis = _discharge_file(tmp_path, [("2026-04-29 10:40:00", 0.7), ("2026-04-29 10:45:00", 0.7)])
    before = dis.read_bytes()
    rep = _report(tmp_path, [
        ("2026-04-29 08:45:00", 0.7),            # = 10:45 local, overlaps
        ("2026-04-29 08:50:00", 3.0),            # new
        ("2026-04-29 08:55:00", 4.0),            # new
    ])
    s = append_report(rep, dis)
    assert s["written"] and s["rows_to_append"] == 2 and s["overlap_mismatches"] == 0
    after = dis.read_bytes()
    assert after.startswith(before)                          # existing data untouched
    df = load_discharge(dis)
    assert len(df) == 4 and df.timestamp.is_monotonic_increasing
    assert (tmp_path / s["backup"].split("\\")[-1]).exists()


def test_overlap_mismatch_blocks_writing(tmp_path):
    dis = _discharge_file(tmp_path, [("2026-04-29 10:45:00", 0.7)])
    rep = _report(tmp_path, [("2026-04-29 08:45:00", 9.9), ("2026-04-29 08:50:00", 1.0)])
    s = append_report(rep, dis)
    assert not s["written"] and "warning" in s

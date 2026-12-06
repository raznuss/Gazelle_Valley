import pandas as pd

from gazelle_valley.ims import append_new, parse_records


def _payload(*items):
    return {"data": [{"datetime": t, "channels": [{"id": 1, "name": "Rain", "value": v, "valid": True}]}
                     for t, v in items]}


def test_times_are_converted_to_fixed_gmt_plus_2():
    df = parse_records(_payload(("2026-01-10T12:00:00+02:00", 0.2),     # winter: unchanged
                                ("2026-07-10T12:00:00+03:00", 0.4)))    # summer: 1 h earlier
    assert list(df.timestamp) == [pd.Timestamp("2026-01-10 12:00"), pd.Timestamp("2026-07-10 11:00")]


def test_append_adds_only_new_rows_and_checks_overlap(tmp_path):
    f = tmp_path / "ram.csv"
    f.write_bytes("Date Time,Rain (mm)\r\n01/01/2026 10:00,0\r\n01/01/2026 10:10,0.2\r\n".encode("utf-8-sig"))
    ok = parse_records(_payload(("2026-01-01T12:10:00+02:00", 0.2), ("2026-01-01T12:20:00+02:00", 0.5)))
    s = append_new(ok, f)
    assert s["written"] and s["rows_to_append"] == 1
    assert f.read_text(encoding="utf-8-sig").strip().endswith("01/01/2026 12:20,0.5")

    f2 = tmp_path / "ram2.csv"
    f2.write_bytes("Date Time,Rain (mm)\r\n01/01/2026 12:10,0.9\r\n".encode("utf-8-sig"))
    bad = append_new(ok, f2)
    assert not bad["written"] and "warning" in bad

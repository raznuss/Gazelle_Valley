import numpy as np
import pandas as pd

from gazelle_valley.discharge import (
    assign_season_id, build_event_table, detect_raw_events, merge_close_events,
)


def _series(values, start="2024-01-01 00:00", freq="5min"):
    ts = pd.date_range(start, periods=len(values), freq=freq)
    return pd.DataFrame({"timestamp": ts, "discharge_cms": values})


def test_single_event_boundaries_peak_and_volume():
    # zero, rise above threshold, fall, zero
    df = detect_raw_events(_series([0, 0.02, 0.05, 0.03, 0, 0]), threshold=0.01)
    ev = build_event_table(df)
    assert len(ev) == 1
    row = ev.iloc[0]
    assert row.flow_start == pd.Timestamp("2024-01-01 00:05") - pd.Timedelta(minutes=5)
    assert row.flow_end == pd.Timestamp("2024-01-01 00:20")
    assert row.flow_peak_m3_s == 0.05
    # sum(Q[i] * dt) with dt = 300 s, first sample excluded
    assert np.isclose(row.flow_total_volume_m3, (0.02 + 0.05 + 0.03 + 0) * 300)


def test_two_events_detected():
    df = detect_raw_events(_series([0, 0.05, 0, 0, 0.04, 0]), threshold=0.01)
    assert len(build_event_table(df)) == 2


def test_merge_close_events_respects_gap():
    ev = pd.DataFrame({
        "flow_start": pd.to_datetime(["2024-01-01 00:00", "2024-01-02 00:00", "2024-01-10 00:00"]),
        "flow_end": pd.to_datetime(["2024-01-01 06:00", "2024-01-02 06:00", "2024-01-10 06:00"]),
        "flow_peak_datetime": pd.to_datetime(["2024-01-01 02:00", "2024-01-02 02:00", "2024-01-10 02:00"]),
        "flow_peak_m3_s": [0.1, 0.3, 0.2],
        "flow_total_volume_m3": [10.0, 20.0, 5.0],
    })
    out = merge_close_events(ev, max_gap_hours=48)
    assert len(out) == 2
    assert out.iloc[0].flow_total_volume_m3 == 30.0
    assert out.iloc[0].flow_peak_m3_s == 0.3
    assert out.iloc[0].flow_end == pd.Timestamp("2024-01-02 06:00")


def test_season_id_starts_in_september():
    df = pd.DataFrame({"flow_start": pd.to_datetime(
        ["2023-10-05", "2024-02-01", "2024-09-10", "2025-01-01"])})
    assert list(assign_season_id(df)) == [101, 102, 201, 202]

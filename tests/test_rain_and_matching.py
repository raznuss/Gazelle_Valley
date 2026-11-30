import numpy as np
import pandas as pd

from gazelle_valley.matching import filter_by_total_rain
from gazelle_valley.rain import identify_rain_events, summarize_rain_for_events


def _rain(values, start="2024-01-01 00:00", freq="10min"):
    idx = pd.date_range(start, periods=len(values), freq=freq, name="date_time")
    return pd.DataFrame({"rain_mm": values}, index=idx)


def test_rain_events_split_by_dry_gap_and_min_total():
    vals = [0.5] * 3 + [0.0] * 60 + [0.4] * 3 + [0.0] * 60 + [0.1]
    ev = identify_rain_events(_rain(vals), min_dry_gap_hours=6, min_event_total_mm=0.5)
    # 1.5 mm event, 1.2 mm event, last 0.1 mm event dropped
    assert len(ev) == 2
    assert np.isclose(ev.total_rain_mm.iloc[0], 1.5)


def test_summarize_rain_total_and_peak_time():
    rain = _rain([0.1, 0.5, 0.2, 0.0])
    rain["rain_intens_10min_mm_hr"] = rain["rain_mm"] * 6
    events = pd.DataFrame({"rain_event_start": [rain.index[0]], "rain_event_end": [rain.index[2]]})
    out = summarize_rain_for_events(events, rain, ["rain_intens_10min_mm_hr"])
    assert np.isclose(out.total_mm.iloc[0], 0.8)
    assert np.isclose(out["max_rain_intens_10min_mm_hr"].iloc[0], 3.0)
    assert out["rain_intens_10min_mm_hr_datetime"].iloc[0] == rain.index[1]


def test_filter_keeps_event_if_any_station_reaches_threshold():
    cols = pd.MultiIndex.from_tuples([("a", "total_mm"), ("b", "total_mm")])
    df = pd.DataFrame([[0.2, 0.3], [0.2, 1.5], [np.nan, np.nan]], columns=cols)
    kept = filter_by_total_rain(df, ["a", "b"], threshold_mm=1.0)
    assert list(kept.index) == [1]

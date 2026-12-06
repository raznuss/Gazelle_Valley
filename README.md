# Gazelle Valley – Rain & Flow Analysis

Rainfall–runoff analysis for the Gazelle Valley urban catchment (Jerusalem, about 1.1 km²).
It detects flow events at the Rakafot discharge gauge, processes three rain gauges,
and matches each flow event to its rainfall.

## Layout

```
src/gazelle_valley/   Python package (all logic)
    config.py         paths and parameters (one place to edit)
    discharge.py      flow event detection, merging, season IDs
    rain.py           gauge processing, intensities, rain events
    matching.py       rain–flow matching, runoff coefficients
    plots.py          plotting helpers
notebooks/            the pipeline, run in order 01 → 04
tests/                unit tests (pytest)
legacy/               original v1 notebooks, kept for reference
experiments/          side work (SWMM visualisation, rain-to-text conversion)
```

## Setup

```powershell
python -m pip install -e ".[dev]"
```

Data lives outside the repo. The default is `D:\Development\RESEARCH\Gazelle_Valley\Data`.
On another machine, set the `GAZELLE_DATA_ROOT` environment variable, or edit `config.py`.
When new gauge files arrive, update the file names in `config.py`.

## Pipeline

| Notebook | What it does | Output |
|---|---|---|
| `01_discharge` | Finds flow events (threshold 0.01 m³/s, merge gap 48 h); volume, peak, times | `flow_events_processed.csv` |
| `02_rain` | Processes 3 gauges (Gazelle Valley, Ziv, Givat Ram); intensities for 10 min – 24 h; July–August set to 0 for the lab gauges (dew); finds rain events | `*_processed.csv`, `rain_events_givat_ram.csv` |
| `03_rain_flow_matching` | Finds the rain window of each flow event; rain statistics per station; runoff coefficient; season IDs (Sep–Aug, e.g. 101); drops events with under 1 mm | `flow_rain_events.csv` |
| `04_hydrographs` | Hydrograph with rain bars for one event or a custom period | plots |

Run the notebooks in order. Notebooks are stored without outputs.

## Adding new discharge data

1. In the YAMMA portal: Reports → Stream History Report → site Emek Hatsvaim, stream `Level (Ra)` (water level, cm).
   Choose the dates from a little before the last row in the discharge file, and export to CSV.
2. Check, then append:

```powershell
python -m gazelle_valley.ingest PATH\TO\HistReport.csv --dry-run
python -m gazelle_valley.ingest PATH\TO\HistReport.csv
```

This does what the old Excel procedure did: UTC + 2 h (no daylight saving), `Level (m) = max(cm/100, 0)`,
and discharge from the rating curve. A dated backup of the discharge file is made first.
Nothing is written if the overlapping rows do not match the existing file.
Then re-run notebooks 01 and 03. The rain files must cover the same dates.

## Tests

```powershell
python -m pytest
```

## Notes

- `legacy/` notebooks need an older pandas (they use the removed `"T"` frequency alias).
  The package gives the same results as `legacy/` (checked on discharge, rain, and matching).
- Requires numpy 2 or newer.

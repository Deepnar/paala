# Paala (पाला)

Nightly frost warnings for rabi farmers in North India, delivered as a Hindi voice note before 5 PM, with an
honest record of how often the warning was right on past winters.

> Work in progress for Winter Hacks 2026 (WeMakeDevs × AWS Builder Center, 17–20 Dec 2026).

## What it does

1. A farmer shares their field location and crop once.
2. Every evening at about 16:30 IST, Paala reads tonight's forecast for the farmer's area (≈ 25 km forecast grid,
   not the exact field) from several weather models.
3. Fixed, explainable rules score the frost risk. Most nights Paala says nothing. When the risk is real, it sends a
   short Hindi voice note with the expected time and temperature and the IMD-recommended action.
4. A backtest replays past winters using only the forecasts that existed at 16:30 IST that day, and reports hits,
   misses and false alarms against a simple baseline.

Paala is not an official IMD warning. It complements IMD's agromet advisories.

## Status

| Part | State |
|---|---|
| Risk rules (`src/common/risk.py`) | done, tested |
| Forecast client (`src/common/openmeteo.py`) | done, tested with fixtures |
| Alert decision and caps (`src/common/alerts.py`) | done, tested |
| Hindi and English messages (`src/common/messages.py`) | done, tested; Hindi needs a native reader |
| Backtest (`src/backtest/`) | code done, tested on synthetic data; real run pending |
| AWS stack (SAM) | not started |
| Telegram bot | not started |
| Dashboard | track record, tonight's map and how-it-works pages, on sample data until real results land |
| Bot and nightly run | sign-up, commands, alert decisions and morning follow-up as tested code; not yet live |

## How Paala decides

For each weather model (ECMWF IFS, GFS, ICON) Paala takes tonight's minimum 2 m temperature between 18:00 and 09:00
and the cloud and wind over the coldest six hours. On a clear, calm night the crop surface runs colder than the
screen, so the estimate is lowered by up to 3 °C. A model "sees frost" when that estimate reaches the crop's
threshold. The level is HIGH when at least two of three models agree and the median estimate is a degree below the
threshold, MEDIUM when at least one agrees. That is model agreement, not a probability. When models disagree by
more than 4 °C or the forecast run is stale, Paala says it is not sure instead.

An alert goes out only if the crop is in a frost-sensitive stage (from the sowing month), at most once a night and
three times a week (a HIGH night overrides the weekly cap). Most nights Paala says nothing.

## Forecast vintage

The evening decision uses the 00 UTC run of the same day, which is ready by about 10:30 IST. The backtest uses
Open-Meteo's Previous Runs data (each hour's value as forecast at least 24 hours earlier), so it never sees a
forecast that did not exist at 16:30 IST. The Historical Forecast API is not used for scoring, because it is
stitched from later runs.

## Development

```bash
uv sync
uv run pytest
uv run ruff check .

# score tonight for one place (needs internet)
PYTHONPATH=src python -m tonight --lat 29.91 --lon 73.88 --crop mustard --sow 10

# station minima from NOAA GSOD for the backtest towns (prints the station picked for each town)
PYTHONPATH=src python scripts/fetch_gsod.py --split tune

# backtest on the training seasons against those stations; the held-out winter needs --final
PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json

# same, plus every night's per-model features for tuning thresholds offline
PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json \
  --dump-nights results/tune_nights.json

# fit each model's warm bias and the clear-night thresholds on those tune nights, with a leave-one-winter-out check
PYTHONPATH=src python -m backtest.tune results/tune_nights.json --out results/tune_fit.json

# regenerate the synthetic sample the dashboard shows until real results exist
PYTHONPATH=src python scripts/make_sample_results.py web/public/sample-results.json
PYTHONPATH=src python scripts/make_sample_tonight.py web/public/sample-tonight.json

# tonight's nightly run against made-up farms in the backtest towns: prints what would be sent, sends nothing
PYTHONPATH=src python scripts/dry_run_night.py --lang en --map-out web/public/tonight.json
```

Dashboard (Vite + React):

```bash
cd web
npm install
npm run dev     # loads /results.json, falls back to /sample-results.json with a SAMPLE banner
npm run build
```

## Data

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

## License

MIT

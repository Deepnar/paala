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
| Risk rules (`src/common/risk.py`) | in progress |
| Forecast client (`src/common/openmeteo.py`) | in progress |
| Backtest | not started |
| AWS stack (SAM) | not started |
| Telegram bot | not started |
| Dashboard | not started |

## Development

```bash
uv run --extra dev pytest
uv run --extra dev ruff check .
```

## Data

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

## License

MIT

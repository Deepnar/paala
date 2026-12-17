"""Observed truth for the backtest: what the night's minimum temperature actually was.

Preferred: station daily minimum (NOAA GSOD or a Meteostat export). Fallback: ERA5 reanalysis from Open-Meteo,
which must be labelled "agreement with reanalysis, not skill" wherever it is shown.

The night that starts on date D reaches its minimum near dawn on D+1, so the truth for night D is the daily minimum
of D+1. GSOD days are UTC days; dawn in India (~01:00-02:00 UTC) falls inside the same UTC date, so this holds.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

GSOD_MISSING = 9999.9
# A station file must hold the next-morning minimum for at least this share of a split's nights to be used for that
# split; otherwise the town falls back to ERA5 for it. Agra's station covered 47% of the tune nights. (judgement)
MIN_STATION_COVERAGE = 0.4


@dataclass(frozen=True)
class Truth:
    source: str  # e.g. "station:GSOD 42123" or "reanalysis:ERA5"
    tmin: dict[date, float] = field(default_factory=dict)  # calendar date -> daily minimum, °C

    @property
    def is_station(self) -> bool:
        return self.source.startswith("station:")

    def for_night(self, night_date: date) -> float | None:
        return self.tmin.get(night_date + timedelta(days=1))


def f_to_c(f: float) -> float:
    return (f - 32.0) * 5.0 / 9.0


def parse_gsod_csv(text: str) -> dict[date, float]:
    """NOAA GSOD daily CSV: DATE (YYYY-MM-DD) and MIN in °F, 9999.9 when missing. (verify column names)"""
    out: dict[date, float] = {}
    for row in csv.DictReader(io.StringIO(text)):
        raw = (row.get("MIN") or "").strip().rstrip("*")
        if not raw:
            continue
        val = float(raw)
        if val >= GSOD_MISSING:
            continue
        out[date.fromisoformat(row["DATE"].strip())] = round(f_to_c(val), 2)
    return out


def parse_meteostat_csv(text: str) -> dict[date, float]:
    """Meteostat daily export with a header: date, tmin (°C) among other columns."""
    out: dict[date, float] = {}
    for row in csv.DictReader(io.StringIO(text)):
        raw = (row.get("tmin") or "").strip()
        if raw:
            out[date.fromisoformat(row["date"].strip()[:10])] = float(raw)
    return out


def load_station_csv(path: Path) -> Truth:
    """Load a station file; the format is detected from its header."""
    text = path.read_text(encoding="utf-8")
    header = text.splitlines()[0] if text else ""
    if "MIN" in header and "DATE" in header:
        station = ""
        first = next(csv.DictReader(io.StringIO(text)), None)
        if first and first.get("STATION"):
            station = first["STATION"].strip()
        return Truth(f"station:GSOD {station}".strip(), parse_gsod_csv(text))
    if "tmin" in header and "date" in header:
        return Truth(f"station:Meteostat {path.stem}", parse_meteostat_csv(text))
    raise ValueError(f"unrecognised station file format: {path}")

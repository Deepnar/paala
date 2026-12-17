"""Find and fetch NOAA GSOD station data, the preferred truth for the backtest.

GSOD (Global Surface Summary of the Day) gives each station's daily minimum. Stations are listed in NOAA's
isd-history.csv; each station-year is one CSV named <USAF><WBAN>.csv. This module only builds URLs, picks
stations and joins files; the download itself happens in scripts/fetch_gsod.py, run on a laptop.
"""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass
from datetime import date

ISD_HISTORY_URL = "https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv"
GSOD_URL = "https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/{station}.csv"


@dataclass(frozen=True)
class Station:
    id: str  # USAF + WBAN, the GSOD file name
    name: str
    lat: float
    lon: float
    begin: date
    end: date


def _ymd(raw: str) -> date | None:
    raw = raw.strip()
    if len(raw) != 8 or not raw.isdigit():
        return None
    return date(int(raw[:4]), int(raw[4:6]), int(raw[6:]))


def parse_isd_history(text: str, country: str = "IN") -> list[Station]:
    """Stations of one country with a position and a period of record."""
    out: list[Station] = []
    for row in csv.DictReader(io.StringIO(text)):
        if (row.get("CTRY") or "").strip() != country:
            continue
        try:
            lat, lon = float(row["LAT"]), float(row["LON"])
        except (KeyError, ValueError):
            continue
        begin, end = _ymd(row.get("BEGIN", "")), _ymd(row.get("END", ""))
        if begin is None or end is None or (lat == 0 and lon == 0):
            continue
        sid = f"{row['USAF'].strip()}{row['WBAN'].strip()}"
        out.append(Station(sid, (row.get("STATION NAME") or "").strip(), lat, lon, begin, end))
    return out


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def nearest_station(
    stations: list[Station], lat: float, lon: float, start: date, end: date, max_km: float = 40.0
) -> tuple[Station, float] | None:
    """The closest station whose record covers start..end, within max_km; None if there is none."""
    best: tuple[Station, float] | None = None
    for s in stations:
        if s.begin > start or s.end < end:
            continue
        d = distance_km(lat, lon, s.lat, s.lon)
        if d <= max_km and (best is None or d < best[1]):
            best = (s, d)
    return best


def gsod_url(station_id: str, year: int) -> str:
    return GSOD_URL.format(year=year, station=station_id)


def join_csvs(texts: list[str]) -> str:
    """Join several GSOD year files into one, keeping a single header."""
    lines: list[str] = []
    for i, text in enumerate(t for t in texts if t.strip()):
        rows = text.strip().splitlines()
        lines.extend(rows if i == 0 else rows[1:])
    return "\n".join(lines) + "\n" if lines else ""

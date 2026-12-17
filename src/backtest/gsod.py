"""Find and fetch NOAA GSOD station data, the preferred truth for the backtest.

GSOD (Global Surface Summary of the Day) gives each station's daily minimum. Stations are listed in NOAA's
isd-history.csv; each station-year is one CSV named <USAF><WBAN>.csv. This module only builds URLs, picks
stations and joins files; the download itself happens in scripts/fetch_gsod.py, run on a laptop.
"""

from __future__ import annotations

import csv
import io
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

ISD_HISTORY_URL = "https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv"
END_LAG_YEARS = 3  # a station whose listed END is older than this before the season is treated as closed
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


def candidates(
    stations: list[Station], lat: float, lon: float, start: date, max_km: float = 40.0
) -> list[tuple[Station, float]]:
    """Stations within max_km that had opened by `start` and reported in the last few years, nearest first.

    The END date in isd-history.csv is only used to drop long-closed stations. It is not trusted to say a station
    covers a season: the list can lag the daily files, and on 17 Dec 2026 the END dates of the stations near all
    nine towns fell before the 2025-26 season ended, so the test season found no station at all. Coverage is
    checked on the downloaded days instead, with `pick_station`.
    """
    recent = start - timedelta(days=365 * END_LAG_YEARS)
    near = [(s, distance_km(lat, lon, s.lat, s.lon)) for s in stations if s.begin <= start and s.end >= recent]
    return sorted(((s, d) for s, d in near if d <= max_km), key=lambda x: x[1])


def pick_station(
    cands: Sequence[tuple[Station, float]],
    days_for: Callable[[Station], dict[date, float]],
    night_sets: Sequence[Sequence[date]],
    min_coverage: float,
) -> tuple[Station, float, dict[date, float], list[float]] | None:
    """The candidate whose downloaded minima cover the most nights, nearest first on ties.

    Each candidate needs at least `min_coverage` on one of `night_sets` (one per season split). Returns the station,
    its distance, its days and its coverage per night set; None when no candidate has enough data.
    """
    best: tuple[int, Station, float, dict[date, float], list[float]] | None = None
    for st, km in cands:
        days = days_for(st)
        covs = [coverage(days, nights) for nights in night_sets]
        if not any(c >= min_coverage for c in covs):
            continue
        covered = sum(round(c * len(n)) for c, n in zip(covs, night_sets, strict=True))
        if best is None or covered > best[0]:
            best = (covered, st, km, days, covs)
    return None if best is None else best[1:]


def coverage(days: dict[date, float], nights: Sequence[date]) -> float:
    """Share of nights whose truth (the next morning's minimum) is in `days`."""
    if not nights:
        return 0.0
    return sum(1 for n in nights if n + timedelta(days=1) in days) / len(nights)


def describe(
    town: str, st: Station, km: float, days: dict[date, float], names: Sequence[str], covs: Sequence[float]
) -> str:
    """One line per town for the fetch printout: the station, how far it is, where its data stops, and coverage.

    The last day with a minimum is printed because a station can be listed, downloaded and still have nothing for a
    season: on 17 Dec 2026 every matched station's files stopped in 2025, so the test season had 0% coverage while
    the download looked normal. Naming the date makes a gap in NOAA's data read as a gap, not a code fault.
    """
    last = max(days) if days else None
    cov = ", ".join(f"{n} {c:.0%}" for n, c in zip(names, covs, strict=True))
    ends = f"data ends {last.isoformat()}" if last else "no data"
    line = f"{town}: {st.name} ({st.id}), {km:.0f} km away, {len(days)} days, {ends}; nights covered: {cov}"
    empty = [n for n, c in zip(names, covs, strict=True) if c == 0]
    if empty:
        line += f"; NOAA has nothing for {', '.join(empty)}, so the runner uses ERA5 there"
    return line


def gsod_url(station_id: str, year: int) -> str:
    return GSOD_URL.format(year=year, station=station_id)


def join_csvs(texts: list[str]) -> str:
    """Join several GSOD year files into one, keeping a single header."""
    lines: list[str] = []
    for i, text in enumerate(t for t in texts if t.strip()):
        rows = text.strip().splitlines()
        lines.extend(rows if i == 0 else rows[1:])
    return "\n".join(lines) + "\n" if lines else ""

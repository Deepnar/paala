"""Open-Meteo clients for tonight's forecast, past forecasts as they were known, and observed truth.

Forecast vintage (PAALA_PLAN.md §5a):
- live and replay use the 00 UTC run of the night's date (Single Runs API);
- the backtest uses the Previous Runs API `*_previous_day1` columns (forecast made at least 24 h earlier);
- the Historical Forecast API is never used for scoring, because it stitches later runs (hindsight).

Only the standard library is used, so Lambda needs no extra packages. Network access goes through `get_json`,
which tests replace. Weather data by Open-Meteo.com (CC BY 4.0).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from common import config
from common.risk import HourlySeries

ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0)"

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
# Endpoint and `run=YYYY-MM-DDTHH:MM` (UTC) as in Open-Meteo's Single Runs docs. `python -m tonight` prints any of
# config.MODELS the run did not return, which is the check that each model name works here.
SINGLE_RUNS_URL = "https://single-runs-api.open-meteo.com/v1/forecast"
# Used by every backtest run so far (17 Dec 2026, all three models returned).
PREVIOUS_RUNS_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

GetJson = Callable[[str], object]


@dataclass(frozen=True)
class Point:
    lat: float
    lon: float


@dataclass(frozen=True)
class CellForecast:
    """All models' hourly series for one point, plus where they came from."""

    lat: float
    lon: float
    elevation: float | None
    run_time: datetime | None  # UTC start of the model run used, when known
    source: str  # "single_run" | "previous_day1" | "forecast"
    series: dict[str, HourlySeries]


class RateLimited(RuntimeError):
    """Open-Meteo's free daily request limit for this IP address is used up."""


def _reason(exc: urllib.error.HTTPError) -> str:
    try:
        return json.loads(exc.read().decode("utf-8")).get("reason") or str(exc)
    except (ValueError, AttributeError, OSError):
        return str(exc)


def http_get_json(url: str, timeout: float = 20.0, retries: int = 2) -> object:
    """GET a JSON document with a small retry for transient errors."""
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "paala-frost/0.1"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and float(exc.headers.get("Retry-After") or 0) > 60:
                raise RateLimited(_reason(exc)) from exc  # daily limit: retrying now cannot help
            if exc.code < 500 and exc.code != 429:
                raise
            last = exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last = exc
        time.sleep(1.5 * (attempt + 1))
    assert last is not None
    raise last


def _params(points: Sequence[Point], hourly: Iterable[str], models: Sequence[str], **extra: str) -> str:
    q = {
        "latitude": ",".join(f"{p.lat:.4f}" for p in points),
        "longitude": ",".join(f"{p.lon:.4f}" for p in points),
        "hourly": ",".join(hourly),
        "models": ",".join(models),
        "timezone": config.TIMEZONE,
        "wind_speed_unit": "ms",
        **extra,
    }
    return urllib.parse.urlencode(q, safe=",:")


def single_run_url(points: Sequence[Point], night_date: date, models: Sequence[str] = config.MODELS) -> str:
    run = f"{night_date.isoformat()}T{config.LIVE_RUN_HOUR_UTC:02d}:00"
    return f"{SINGLE_RUNS_URL}?{_params(points, config.HOURLY_VARS, models, run=run, forecast_days='3')}"


def previous_runs_url(
    points: Sequence[Point], start: date, end: date, models: Sequence[str] = config.MODELS, day: int = 1
) -> str:
    hourly = [f"{v}_previous_day{day}" for v in config.HOURLY_VARS]
    extra = {"start_date": start.isoformat(), "end_date": end.isoformat()}
    return f"{PREVIOUS_RUNS_URL}?{_params(points, hourly, models, **extra)}"


def archive_daily_tmin_url(point: Point, start: date, end: date) -> str:
    """ERA5 reanalysis daily minimum, the labelled fallback truth when no station data exists."""
    q = {
        "latitude": f"{point.lat:.4f}",
        "longitude": f"{point.lon:.4f}",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": "temperature_2m_min",
        "timezone": config.TIMEZONE,
    }
    return f"{ARCHIVE_URL}?{urllib.parse.urlencode(q)}"


def _column(hourly: dict, var: str, model: str, n_models: int) -> list[float | None] | None:
    """Open-Meteo suffixes columns with the model name when several models are requested."""
    for key in (f"{var}_{model}", var if n_models == 1 else None):
        if key and key in hourly:
            return hourly[key]
    return None


def parse_location(
    doc: dict,
    models: Sequence[str],
    source: str,
    run_time: datetime | None = None,
    var_suffix: str = "",
) -> CellForecast:
    """Turn one location's JSON into per-model series. Models with no temperature column are skipped."""
    hourly = doc.get("hourly") or {}
    times = [datetime.fromisoformat(t) for t in hourly.get("time", [])]
    series: dict[str, HourlySeries] = {}
    for m in models:
        cols = {v: _column(hourly, f"{v}{var_suffix}", m, len(models)) for v in config.HOURLY_VARS}
        temp = cols["temperature_2m"]
        if temp is None or all(x is None for x in temp):
            continue
        blank = [None] * len(times)
        series[m] = HourlySeries(
            times=times,
            temperature=temp,
            dew_point=cols["dew_point_2m"] or blank,
            cloud_cover=cols["cloud_cover"] or blank,
            wind_speed=cols["wind_speed_10m"] or blank,
            precipitation=cols["precipitation"],
        )
    return CellForecast(
        lat=doc.get("latitude"),
        lon=doc.get("longitude"),
        elevation=doc.get("elevation"),
        run_time=run_time,
        source=source,
        series=series,
    )


def _as_list(doc: object) -> list[dict]:
    return doc if isinstance(doc, list) else [doc]  # one location -> object, several -> list


def fetch_live(
    points: Sequence[Point],
    night_date: date,
    models: Sequence[str] = config.MODELS,
    get_json: GetJson = http_get_json,
) -> list[CellForecast]:
    """Tonight's forecast from the 00 UTC run of `night_date`, the vintage Paala uses every evening."""
    run_time = datetime.combine(night_date, datetime.min.time()) + timedelta(hours=config.LIVE_RUN_HOUR_UTC)
    docs = _as_list(get_json(single_run_url(points, night_date, models)))
    return [parse_location(d, models, "single_run", run_time) for d in docs]


def fetch_previous_day1(
    points: Sequence[Point],
    start: date,
    end: date,
    models: Sequence[str] = config.MODELS,
    get_json: GetJson = http_get_json,
) -> list[CellForecast]:
    """Backtest forecasts: each hour's value as forecast at least 24 h before it (no hindsight)."""
    docs = _as_list(get_json(previous_runs_url(points, start, end, models)))
    return [parse_location(d, models, "previous_day1", var_suffix="_previous_day1") for d in docs]


def fetch_era5_tmin(point: Point, start: date, end: date, get_json: GetJson = http_get_json) -> dict[date, float]:
    doc = get_json(archive_daily_tmin_url(point, start, end))
    daily = doc.get("daily") or {}
    return {
        date.fromisoformat(d): v
        for d, v in zip(daily.get("time", []), daily.get("temperature_2m_min", []), strict=False)
        if v is not None
    }

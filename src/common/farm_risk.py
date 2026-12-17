"""Tonight's assessment for one farm, from its cell's stored forecast. Shared by /status and the nightly notify."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from common import config
from common.crops import get_crop
from common.risk import Assessment, assess
from common.store import CellNight, Farm

IST = ZoneInfo(config.TIMEZONE)


def local_now(now: datetime) -> datetime:
    """`now` must be timezone-aware; returns naive local time, the way forecasts are keyed."""
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    return now.astimezone(IST).replace(tzinfo=None)


def current_night(now: datetime) -> date:
    """The night a farmer means by "tonight": before noon it is still the night that began yesterday evening."""
    t = local_now(now)
    return t.date() - timedelta(days=1) if t.hour < 12 else t.date()


def run_lag_hours(run_time: datetime | None, night_date: date) -> float | None:
    """How many hours older the forecast run is than the night's normal 00 UTC run (plan §5a). Run times are naive UTC.

    The night's own run gives 0, whatever the time of day, so an evening check never counts it as stale.
    """
    if run_time is None:
        return None
    expected = datetime.combine(night_date, datetime.min.time()) + timedelta(hours=config.LIVE_RUN_HOUR_UTC)
    return (expected - run_time).total_seconds() / 3600


def assess_farm(farm: Farm, cn: CellNight) -> Assessment:
    """Score the farm's night from its cell's stored forecast; the same call serves the nightly notify and /status."""
    if farm.crop is None:
        raise ValueError("farm has no crop yet")
    lag = run_lag_hours(cn.run_time, cn.night_date)
    return assess(cn.models, crit_c=get_crop(farm.crop).crit_c, farm_offset=farm.offset, run_lag_h=lag)

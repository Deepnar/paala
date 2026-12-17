"""Tonight's assessment for one farm, from its cell's stored forecast. Shared by /status and the nightly notify."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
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


def run_age_hours(cn: CellNight, now: datetime) -> float | None:
    """Hours since the forecast run started. Run times are naive UTC."""
    if cn.run_time is None:
        return None
    return (now.astimezone(UTC).replace(tzinfo=None) - cn.run_time).total_seconds() / 3600


def assess_farm(farm: Farm, cn: CellNight, run_age_h: float | None = None) -> Assessment:
    if farm.crop is None:
        raise ValueError("farm has no crop yet")
    return assess(cn.models, crit_c=get_crop(farm.crop).crit_c, farm_offset=farm.offset, run_age_h=run_age_h)

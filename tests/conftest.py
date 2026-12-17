from datetime import date, datetime, timedelta

import pytest

from common.risk import HourlySeries, Rules

NIGHT = date(2026, 12, 18)

# The rule mechanics are tested against the planning starting values (PAALA_PLAN.md §4), so the tests don't move
# each time the tuned values in config.py change.
PLANNING_RULES = Rules(
    offset_clear_c=3.0,
    clear_cloud_pct=30.0,
    clear_wind_ms=2.0,
    partly_cloud_pct=60.0,
    partly_wind_ms=3.5,
    high_margin_c=1.0,
    not_sure_spread_c=4.0,
    model_bias_c={},
)


def make_series(
    tmin: float,
    cloud: float = 10.0,
    wind: float = 1.0,
    rain_per_hour: float = 0.0,
    coldest_hour: int = 6,
) -> HourlySeries:
    """48 hours from 00:00 on NIGHT; temperature dips to `tmin` at `coldest_hour` the next morning."""
    start = datetime.combine(NIGHT, datetime.min.time())
    times = [start + timedelta(hours=h) for h in range(48)]
    coldest = datetime.combine(NIGHT + timedelta(days=1), datetime.min.time()) + timedelta(hours=coldest_hour)
    temps = [tmin + abs((t - coldest).total_seconds()) / 3600 * 0.8 for t in times]
    return HourlySeries(
        times=times,
        temperature=temps,
        dew_point=[t - 2 for t in temps],
        cloud_cover=[cloud] * 48,
        wind_speed=[wind] * 48,
        precipitation=[rain_per_hour] * 48,
    )


@pytest.fixture
def night():
    return NIGHT

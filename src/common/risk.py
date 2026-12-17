"""Frost risk rules. Pure functions only: no network, no AWS, no clock.

The same code scores tonight's forecast in Lambda, past nights in the backtest, and the replay night. Rules decide;
nothing here is learned or generated. See PAALA_PLAN.md §4.

Inputs are hourly series in local time (Asia/Kolkata, naive datetimes as Open-Meteo returns them with a
`timezone` parameter). Wind is in m/s.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from enum import IntEnum

from common import config


class Level(IntEnum):
    NONE = 0
    MEDIUM = 1
    HIGH = 2


@dataclass(frozen=True)
class HourlySeries:
    """One model's hourly forecast. Missing values are None."""

    times: Sequence[datetime]
    temperature: Sequence[float | None]
    dew_point: Sequence[float | None]
    cloud_cover: Sequence[float | None]
    wind_speed: Sequence[float | None]
    precipitation: Sequence[float | None] | None = None

    def __post_init__(self) -> None:
        n = len(self.times)
        cols = [self.temperature, self.dew_point, self.cloud_cover, self.wind_speed]
        if self.precipitation is not None:
            cols.append(self.precipitation)
        if any(len(c) != n for c in cols):
            raise ValueError("all hourly columns must have the same length as times")


@dataclass(frozen=True)
class ModelFeatures:
    """What one model says about one night, before any crop is considered."""

    model: str
    tmin: float  # °C, 2 m screen temperature
    tmin_time: datetime
    cloud: float  # % mean over the coldest hours
    wind: float  # m/s mean over the coldest hours
    dewgap: float  # tmin minus the lowest dew point in the window
    rain_24h: float | None  # mm from 17:00 on the night's date, if precipitation was given


@dataclass(frozen=True)
class Assessment:
    """Frost risk for one farm (crop threshold + offset) on one night."""

    level: Level
    not_sure: bool
    not_sure_reasons: tuple[str, ...]
    agreeing: int  # models whose ground estimate is at or below the crop threshold
    n_models: int
    severity: float | None  # median ground estimate across models, °C
    tmin_median: float | None
    tmin_spread: float | None  # max minus min Tmin across models
    coldest_time: datetime | None
    clear_calm: bool  # the median model sees a clear, calm night
    rain_24h: float | None  # median across models
    crit_c: float
    ground_est: Mapping[str, float] = field(default_factory=dict)

    @property
    def agreement_text(self) -> str:
        """Plain wording. This is model agreement, never a probability of frost."""
        return f"{self.agreeing} of {self.n_models} weather models"


@dataclass(frozen=True)
class Rules:
    """The tunable numbers behind an assessment. Defaults come from `config`; the backtest tuner tries others."""

    offset_clear_c: float = config.OFFSET_CLEAR_C
    clear_cloud_pct: float = config.CLEAR_CLOUD_PCT
    clear_wind_ms: float = config.CLEAR_WIND_MS
    partly_cloud_pct: float = config.PARTLY_CLOUD_PCT
    partly_wind_ms: float = config.PARTLY_WIND_MS
    high_margin_c: float = config.HIGH_SEVERITY_MARGIN_C
    not_sure_spread_c: float = config.NOT_SURE_SPREAD_C
    model_bias_c: Mapping[str, float] = field(default_factory=lambda: dict(config.MODEL_BIAS_C))

    def tmin(self, f: ModelFeatures) -> float:
        """The model's Tmin with its known warm bias taken off."""
        return f.tmin - self.model_bias_c.get(f.model, 0.0)


DEFAULT_RULES = Rules()


def night_window(night_date: date) -> tuple[datetime, datetime]:
    """Start and end (inclusive) of the night that begins on `night_date`."""
    start = datetime.combine(night_date, time(config.NIGHT_START_HOUR))
    end = datetime.combine(night_date + timedelta(days=1), time(config.NIGHT_END_HOUR))
    return start, end


def radiative_factor(cloud_pct: float, wind_ms: float, rules: Rules = DEFAULT_RULES) -> float:
    """1.0 for a clear, calm night (strong ground cooling), 0.5 for partly clear, 0.0 otherwise."""
    if cloud_pct < rules.clear_cloud_pct and wind_ms < rules.clear_wind_ms:
        return 1.0
    if cloud_pct < rules.partly_cloud_pct and wind_ms < rules.partly_wind_ms:
        return 0.5
    return 0.0


def model_features(model: str, series: HourlySeries, night_date: date) -> ModelFeatures | None:
    """Summarise one model's forecast for one night. None if the night has no usable hours."""
    start, end = night_window(night_date)
    rows = [
        (t, temp, dew, cloud, wind)
        for t, temp, dew, cloud, wind in zip(
            series.times, series.temperature, series.dew_point, series.cloud_cover, series.wind_speed, strict=True
        )
        if start <= t <= end and temp is not None and cloud is not None and wind is not None
    ]
    if not rows:
        return None

    coldest = sorted(rows, key=lambda r: r[1])[: config.COLD_HOURS]
    tmin_time, tmin = coldest[0][0], coldest[0][1]
    dews = [r[2] for r in rows if r[2] is not None]
    dewgap = tmin - min(dews) if dews else float("nan")

    rain = None
    if series.precipitation is not None:
        r_start = datetime.combine(night_date, time(17))
        r_end = r_start + timedelta(hours=24)
        vals = [
            p for t, p in zip(series.times, series.precipitation, strict=True) if r_start <= t < r_end and p is not None
        ]
        rain = sum(vals) if vals else None

    return ModelFeatures(
        model=model,
        tmin=tmin,
        tmin_time=tmin_time,
        cloud=statistics.fmean(r[3] for r in coldest),
        wind=statistics.fmean(r[4] for r in coldest),
        dewgap=dewgap,
        rain_24h=rain,
    )


def ground_estimate(f: ModelFeatures, farm_offset: float = 0.0, rules: Rules = DEFAULT_RULES) -> float:
    """Estimated crop-level temperature: bias-corrected Tmin, colder still on clear, calm nights."""
    return rules.tmin(f) - rules.offset_clear_c * radiative_factor(f.cloud, f.wind, rules) - farm_offset


def assess(
    models: Mapping[str, ModelFeatures],
    crit_c: float,
    farm_offset: float = 0.0,
    run_lag_h: float | None = None,
    rules: Rules = DEFAULT_RULES,
) -> Assessment:
    """Score one night for one crop threshold.

    HIGH: at least 2/3 of models see frost and the median ground estimate is at least 1 °C below the threshold.
    MEDIUM: at least 1/3 of models see frost. Otherwise NONE.
    Not sure: too few models, models disagree on Tmin by more than `NOT_SURE_SPREAD_C`, or the run is more than
    `MAX_RUN_LAG_H` hours older than the night's normal 00 UTC run.
    Tmin is used after each model's warm bias is taken off (`Rules.model_bias_c`).
    """
    feats = list(models.values())
    n = len(feats)
    reasons: list[str] = []
    if n < config.MIN_MODELS:
        reasons.append("too_few_models")
    if run_lag_h is not None and run_lag_h > config.MAX_RUN_LAG_H:
        reasons.append("stale_run")

    if n == 0:
        return Assessment(
            level=Level.NONE,
            not_sure=True,
            not_sure_reasons=tuple(reasons),
            agreeing=0,
            n_models=0,
            severity=None,
            tmin_median=None,
            tmin_spread=None,
            coldest_time=None,
            clear_calm=False,
            rain_24h=None,
            crit_c=crit_c,
        )

    ground = {f.model: ground_estimate(f, farm_offset, rules) for f in feats}
    agreeing = sum(1 for g in ground.values() if g <= crit_c)
    severity = statistics.median(ground.values())
    tmins = [rules.tmin(f) for f in feats]
    spread = max(tmins) - min(tmins)
    if spread > rules.not_sure_spread_c:
        reasons.append("models_disagree")

    # Integer comparisons avoid float trouble with 2/3.
    if 3 * agreeing >= 2 * n and severity <= crit_c - rules.high_margin_c:
        level = Level.HIGH
    elif 3 * agreeing >= n and agreeing > 0:
        level = Level.MEDIUM
    else:
        level = Level.NONE

    by_tmin = sorted(feats, key=rules.tmin)
    mid = by_tmin[(n - 1) // 2]
    rains = [f.rain_24h for f in feats if f.rain_24h is not None]

    return Assessment(
        level=level,
        not_sure=bool(reasons),
        not_sure_reasons=tuple(reasons),
        agreeing=agreeing,
        n_models=n,
        severity=severity,
        tmin_median=statistics.median(tmins),
        tmin_spread=spread,
        coldest_time=mid.tmin_time,
        clear_calm=radiative_factor(mid.cloud, mid.wind, rules) == 1.0,
        rain_24h=statistics.median(rains) if rains else None,
        crit_c=crit_c,
        ground_est=ground,
    )

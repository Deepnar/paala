from datetime import datetime
from functools import partial

import pytest
from conftest import NIGHT, PLANNING_RULES, make_series

from common import risk
from common.risk import HourlySeries, Level, model_features, night_window

assess = partial(risk.assess, rules=PLANNING_RULES)
ground_estimate = partial(risk.ground_estimate, rules=PLANNING_RULES)
radiative_factor = partial(risk.radiative_factor, rules=PLANNING_RULES)


def feats(*tmins, cloud=10.0, wind=1.0):
    return {
        f"m{i}": model_features(f"m{i}", make_series(t, cloud=cloud, wind=wind), NIGHT) for i, t in enumerate(tmins)
    }


def test_night_window_spans_18_to_09():
    start, end = night_window(NIGHT)
    assert start == datetime(2026, 12, 18, 18)
    assert end == datetime(2026, 12, 19, 9)


@pytest.mark.parametrize(
    ("cloud", "wind", "expected"),
    [(10, 1.0, 1.0), (29.9, 1.9, 1.0), (30, 1.0, 0.5), (50, 3.0, 0.5), (60, 1.0, 0.0), (10, 3.5, 0.0)],
)
def test_radiative_factor(cloud, wind, expected):
    assert radiative_factor(cloud, wind) == expected


def test_model_features_finds_minimum_in_window():
    f = model_features("m", make_series(2.0, coldest_hour=6), NIGHT)
    assert f.tmin == pytest.approx(2.0)
    assert f.tmin_time == datetime(2026, 12, 19, 6)
    assert f.cloud == 10.0
    assert f.wind == 1.0
    assert f.dewgap == pytest.approx(2.0)


def test_minimum_outside_window_is_ignored():
    # Coldest hour at 11:00 next day is after the window ends at 09:00.
    f = model_features("m", make_series(0.0, coldest_hour=11), NIGHT)
    assert f.tmin_time == datetime(2026, 12, 19, 9)
    assert f.tmin == pytest.approx(0.0 + 2 * 0.8)


def test_rain_summed_over_24h_from_17():
    f = model_features("m", make_series(5.0, rain_per_hour=0.5), NIGHT)
    assert f.rain_24h == pytest.approx(12.0)


def test_missing_values_skipped_and_empty_night_is_none():
    s = make_series(2.0)
    blank = HourlySeries(
        times=s.times,
        temperature=[None] * 48,
        dew_point=s.dew_point,
        cloud_cover=s.cloud_cover,
        wind_speed=s.wind_speed,
    )
    assert model_features("m", blank, NIGHT) is None


def test_mismatched_columns_rejected():
    s = make_series(2.0)
    with pytest.raises(ValueError):
        HourlySeries(s.times, s.temperature[:-1], s.dew_point, s.cloud_cover, s.wind_speed)


def test_ground_estimate_colder_on_clear_calm_night():
    clear = model_features("m", make_series(2.0), NIGHT)
    cloudy = model_features("m", make_series(2.0, cloud=90), NIGHT)
    assert ground_estimate(clear) == pytest.approx(2.0 - PLANNING_RULES.offset_clear_c)
    assert ground_estimate(cloudy) == pytest.approx(2.0)
    assert ground_estimate(clear, farm_offset=1.0) == pytest.approx(2.0 - PLANNING_RULES.offset_clear_c - 1.0)


def test_high_when_all_models_agree_and_severe():
    a = assess(feats(1.0, 1.5, 2.0), crit_c=0.0)
    assert a.level is Level.HIGH
    assert a.agreeing == 3 and a.n_models == 3
    assert not a.not_sure
    assert a.clear_calm
    assert a.agreement_text == "3 of 3 weather models"


def test_medium_when_one_model_agrees():
    a = assess(feats(2.5, 6.0, 6.5), crit_c=0.0)
    assert a.level is Level.MEDIUM
    assert a.agreeing == 1


def test_two_of_three_but_not_severe_is_medium():
    # ground estimates: -0.5, -0.2, 3.5 -> median -0.2, not <= -1
    a = assess(feats(2.5, 2.8, 6.5), crit_c=0.0)
    assert a.agreeing == 2
    assert a.level is Level.MEDIUM


def test_none_on_cloudy_night():
    a = assess(feats(2.0, 2.5, 3.0, cloud=90), crit_c=0.0)
    assert a.level is Level.NONE


def test_wheat_threshold_more_tolerant():
    f = feats(2.5, 2.8, 3.0)
    assert assess(f, crit_c=0.0).level >= Level.MEDIUM
    assert assess(f, crit_c=-2.0).level is Level.NONE


def test_not_sure_when_models_disagree():
    a = assess(feats(0.0, 1.0, 5.0), crit_c=0.0)
    assert a.not_sure
    assert "models_disagree" in a.not_sure_reasons


def test_not_sure_when_run_is_stale():
    a = assess(feats(1.0, 1.5, 2.0), crit_c=0.0, run_lag_h=13)
    assert a.not_sure_reasons == ("stale_run",)


def test_not_sure_with_one_model():
    a = assess(feats(1.0), crit_c=0.0)
    assert "too_few_models" in a.not_sure_reasons


def test_no_models():
    a = assess({}, crit_c=0.0)
    assert a.level is Level.NONE and a.not_sure and a.severity is None


def test_rain_median_reported():
    f = {
        "a": model_features("a", make_series(5.0, rain_per_hour=0.5), NIGHT),
        "b": model_features("b", make_series(5.0, rain_per_hour=0.0), NIGHT),
        "c": model_features("c", make_series(5.0, rain_per_hour=0.25), NIGHT),
    }
    assert assess(f, crit_c=0.0).rain_24h == pytest.approx(6.0)


def test_model_bias_is_taken_off_before_scoring():
    from common.risk import Rules

    cloudy = model_features("m", make_series(2.0, cloud=90), NIGHT)
    assert ground_estimate(cloudy, rules=Rules(model_bias_c={"m": 2.5})) == pytest.approx(-0.5)
    assert ground_estimate(cloudy, rules=Rules(model_bias_c={"other": 2.5})) == pytest.approx(2.0)


def test_run_lag_counts_from_the_nights_normal_run():
    from datetime import date, datetime

    from common.farm_risk import run_lag_hours

    night = date(2026, 12, 17)
    assert run_lag_hours(datetime(2026, 12, 17, 0), night) == 0
    assert run_lag_hours(datetime(2026, 12, 16, 18), night) == 6
    assert run_lag_hours(datetime(2026, 12, 16, 0), night) == 24
    assert run_lag_hours(None, night) is None

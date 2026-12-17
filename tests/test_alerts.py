from datetime import date, timedelta

from conftest import NIGHT, PLANNING_RULES, make_series

from common.alerts import Kind, alerts_in_last_week, decide
from common.risk import assess, model_features


def assessment(*tmins, cloud=10.0, crit=0.0, run_lag_h=None):
    f = {f"m{i}": model_features(f"m{i}", make_series(t, cloud=cloud), NIGHT) for i, t in enumerate(tmins)}
    return assess(f, crit_c=crit, run_lag_h=run_lag_h, rules=PLANNING_RULES)


HIGH = assessment(1.0, 1.5, 2.0)
MEDIUM = assessment(2.5, 6.0, 6.5)
NONE = assessment(8.0, 8.5, 9.0)


def d(a, **kw):
    base = dict(sensitive=True, active=True, night_date=NIGHT)
    return decide(a, **{**base, **kw})


def test_alert_on_high_and_medium():
    assert d(HIGH).kind is Kind.ALERT
    assert d(MEDIUM).kind is Kind.ALERT


def test_silent_on_no_risk():
    assert d(NONE).kind is None


def test_silent_when_stopped_or_not_sensitive():
    assert d(HIGH, active=False).reason == "stopped"
    assert d(HIGH, sensitive=False).reason == "crop_not_sensitive"


def test_one_per_night():
    assert d(HIGH, sent_tonight=1).kind is None


def test_weekly_cap_blocks_medium_but_not_high():
    past = [NIGHT - timedelta(days=i) for i in (1, 2, 3)]
    assert d(MEDIUM, past_alert_nights=past).reason == "weekly_cap"
    assert d(HIGH, past_alert_nights=past).kind is Kind.ALERT


def test_week_window_is_six_previous_nights():
    past = [NIGHT - timedelta(days=i) for i in (1, 6, 7, 0)]
    assert alerts_in_last_week(NIGHT, past) == 2
    assert alerts_in_last_week(date(2026, 1, 1), []) == 0


def test_not_sure_message_only_when_frost_plausible():
    cold_disagree = assessment(0.0, 1.0, 6.0)
    warm_disagree = assessment(10.0, 11.0, 16.0)
    assert d(cold_disagree).kind is Kind.NOT_SURE
    assert d(warm_disagree).kind is None


def test_stale_run_goes_not_sure():
    assert d(assessment(1.0, 1.5, 2.0, run_lag_h=20)).kind is Kind.NOT_SURE

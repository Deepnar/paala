import pytest
from conftest import NIGHT, make_series

from common.crops import get_crop
from common.messages import frost_alert, not_sure
from common.risk import assess, model_features

MUSTARD = get_crop("mustard")


def assessment(*tmins, rain=0.0, crit=0.0):
    f = {f"m{i}": model_features(f"m{i}", make_series(t, rain_per_hour=rain), NIGHT) for i, t in enumerate(tmins)}
    return assess(f, crit_c=crit)


def test_hindi_alert_has_level_time_advice_and_disclaimer():
    m = frost_alert(assessment(1.0, 1.5, 2.0), MUSTARD, "hi")
    assert "ज़्यादा" in m.text
    assert "सुबह 6 बजे" in m.text
    assert "हल्का पानी" in m.text
    assert "आधिकारिक चेतावनी नहीं" in m.text
    assert "सरसों" in m.text
    assert "3 में से 3" in m.text


def test_speech_has_no_symbols():
    m = frost_alert(assessment(-1.2, -1.0, -0.8), MUSTARD, "hi")
    assert "°" not in m.speech and "/stop" not in m.speech
    assert "माइनस 1 डिग्री" in m.speech


def test_rain_replaces_irrigation_advice():
    m = frost_alert(assessment(1.0, 1.5, 2.0, rain=0.5), MUSTARD, "hi")
    assert "पानी न लगाएँ" in m.text
    assert "हल्का पानी लगाएँ" not in m.text


def test_english_alert_never_says_probability():
    m = frost_alert(assessment(2.5, 6.0, 6.5), MUSTARD, "en")
    assert "moderate" in m.text
    assert "%" not in m.text and "chance" not in m.text
    assert "1 of 3 weather models" in m.text


def test_alert_needs_risk():
    with pytest.raises(ValueError):
        frost_alert(assessment(9.0, 9.5, 10.0), MUSTARD, "hi")


def test_not_sure_messages():
    assert "साफ़ नहीं" in not_sure("hi").text
    assert "/status" not in not_sure("en").speech


def test_unknown_language():
    with pytest.raises(ValueError):
        not_sure("fr")

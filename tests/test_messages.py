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


def test_punjabi_alert_is_gurmukhi_text_with_hindi_speech():
    a = assessment(1.0, 1.5, 2.0)
    m = frost_alert(a, MUSTARD, "pa", (2, 4))
    assert m.lang == "pa"
    assert "ਕੋਰੇ ਦੀ ਚੇਤਾਵਨੀ" in m.text and "ਸਰ੍ਹੋਂ" in m.text and "ਸਵੇਰੇ 6 ਵਜੇ" in m.text
    assert "ਹਲਕਾ ਪਾਣੀ" in m.text and "ਸਰਕਾਰੀ ਚੇਤਾਵਨੀ ਨਹੀਂ" in m.text and "4 ਚੇਤਾਵਨੀਆਂ ਵਿੱਚੋਂ 2" in m.text
    assert m.speech == frost_alert(a, MUSTARD, "hi", (2, 4)).speech  # Polly has no Punjabi voice
    rain = frost_alert(assessment(1.0, 1.5, 2.0, rain=0.5), MUSTARD, "pa")
    assert "ਪਾਣੀ ਨਾ ਲਾਓ" in rain.text
    assert not_sure("pa").speech == not_sure("hi").speech and "ਪਾਲਾ:" in not_sure("pa").text


def test_cold_night_line_for_animals_and_elderly_only_at_or_below_two():
    cold = assessment(1.0, 1.5, 2.0)
    assert cold.tmin_median <= 2.0
    for lang, word in (("hi", "पशुओं"), ("pa", "ਪਸ਼ੂਆਂ"), ("en", "keep animals")):
        assert word in frost_alert(cold, MUSTARD, lang).text
    assert "पशुओं" in frost_alert(cold, MUSTARD, "hi").speech
    mild = assessment(3.0, 3.5, 4.0, crit=4.0)
    assert mild.tmin_median > 2.0
    assert "keep animals" not in frost_alert(mild, MUSTARD, "en").text


def test_alert_gives_the_crop_level_low_beside_the_air_low_in_every_language():
    a = assessment(2.6, 2.8, 3.0)  # clear and calm: crop level about 4 °C below the air
    assert round(a.tmin_median) == 3 and round(a.severity) == -1
    hi, pa, en = (frost_alert(a, MUSTARD, lang) for lang in ("hi", "pa", "en"))
    assert "हवा का तापमान" in hi.text and "3°C" in hi.text and "फसल के पास लगभग -1°C" in hi.text
    assert "फसल के पास लगभग माइनस 1 डिग्री" in hi.speech
    assert "ਹਵਾ ਦਾ ਤਾਪਮਾਨ" in pa.text and "ਫ਼ਸਲ ਕੋਲ ਲਗਭਗ -1°C" in pa.text
    assert "The air may fall to about 3°C" in en.text and "about -1°C at crop height" in en.text
    assert "about minus 1 degree at crop height" in en.speech


def test_no_crop_level_line_when_it_rounds_to_the_air_low():
    from dataclasses import replace

    a = replace(assessment(2.6, 2.8, 3.0), severity=2.9)
    en = frost_alert(a, MUSTARD, "en")
    assert "crop height" not in en.text and en.text.count("°C") == 1

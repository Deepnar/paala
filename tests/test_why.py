from datetime import UTC, datetime

from conftest import NIGHT, make_series
from pipeline_fakes import NIGHT as PNIGHT
from pipeline_fakes import fake_get_json
from test_bot import CHAT, sign_up, texts

from common.crops import get_crop
from common.risk import assess, model_features
from common.store import MemoryStore
from common.telegram import Incoming
from common.why import why_text
from handlers.bot_handler import handle
from handlers.fetch_score import fetch_score

MUSTARD = get_crop("mustard")
LATER = datetime(2026, 1, 10, 15, 0, tzinfo=UTC)


def features(*tmins, cloud=5.0, wind=1.0):
    names = ("ecmwf_ifs025", "gfs_seamless", "icon_seamless")
    return {
        n: model_features(n, make_series(t, cloud=cloud, wind=wind), NIGHT) for n, t in zip(names, tmins, strict=False)
    }


def test_why_lists_every_model_with_its_numbers_and_verdict():
    m = features(1.0, 3.0, 6.0)
    a = assess(m, crit_c=MUSTARD.crit_c)
    text = why_text(a, m, MUSTARD, "en")
    assert text.count("•") == 3
    assert "ECMWF (Europe)" in text and "GFS (USA)" in text and "ICON (Germany)" in text
    assert "clear and calm" in text
    assert a.agreeing == 2 and "Result: 2 of 3 models show frost" in text
    assert "not an official IMD warning" in text


def test_why_matches_the_assessment_model_by_model():
    m = features(1.0, 3.0, 6.0)
    a = assess(m, crit_c=MUSTARD.crit_c)
    frost_lines = [ln for ln in why_text(a, m, MUSTARD, "en").splitlines() if ln.endswith(": frost")]
    assert len(frost_lines) == a.agreeing


def test_why_in_hindi_and_when_cloudy():
    m = features(5.0, 6.0, 7.0, cloud=90.0, wind=4.0)
    a = assess(m, crit_c=MUSTARD.crit_c)
    text = why_text(a, m, MUSTARD, "hi")
    assert "सुबह 6 बजे" in text and "सरसों" in text and "बादल या हवा" in text and "कोई खास खतरा नहीं" in text


def test_why_command_waits_for_the_forecast_then_explains():
    store = MemoryStore()
    sign_up(store, "en")
    assert "isn't ready" in texts(handle(Incoming(CHAT, text="/why"), store, LATER))[0]
    fetch_score(["29.25_75.75"], PNIGHT, store, LATER, get_json=fake_get_json({(29.25, 75.75): -1.0}))
    reply = texts(handle(Incoming(CHAT, text="/why"), store, LATER))[0]
    assert "How tonight was scored" in reply and "Result: 3 of 3 models show frost, so high risk." in reply


def test_why_in_punjabi():
    m = features(1.0, 3.0, 6.0)
    a = assess(m, crit_c=MUSTARD.crit_c)
    text = why_text(a, m, MUSTARD, "pa")
    assert "ਸਰ੍ਹੋਂ" in text and "ECMWF (ਯੂਰਪ)" in text and "ਸਵੇਰੇ 6 ਵਜੇ" in text
    assert "ਨਤੀਜਾ: 3 ਵਿੱਚੋਂ 2 ਮਾਡਲ ਕੋਰਾ ਦਿਖਾਉਂਦੇ ਹਨ" in text

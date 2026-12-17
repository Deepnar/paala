import json
from datetime import UTC, date, datetime, timedelta

from pipeline_fakes import NIGHT, NOW, fake_get_json, signed_up_farm
from test_messages import assessment

from common.crops import get_crop
from common.messages import frost_alert
from common.store import AlertRecord, Feedback, MemoryStore
from common.track_record import area_record
from handlers.nightly import run_night

AT = datetime(2026, 1, 1, 2, 0, tzinfo=UTC)
COLD = {(29.25, 75.75): 0.5}


def alert(farm_id, night, kind="alert"):
    return AlertRecord(farm_id, night, kind, "high", "t", "s")


def store_with_answers(answers, cell_farm=None):
    """answers: list of (days before NIGHT, frost_seen) for one farm in the cell."""
    farm = cell_farm or signed_up_farm(1)
    s = MemoryStore()
    s.put_farm(farm)
    for days, seen in answers:
        night = NIGHT - timedelta(days=days)
        s.put_alert(alert(farm.farm_id, night))
        if seen is not None:
            s.put_feedback(Feedback(farm.farm_id, night, seen, AT))
    return s, farm


def test_record_counts_yes_and_no_and_skips_unsure_and_unanswered():
    s, farm = store_with_answers([(1, "yes"), (2, "no"), (3, "yes"), (4, "unsure"), (5, None)])
    assert area_record(s, farm.cell_id, NIGHT) == (2, 3)


def test_record_needs_three_answers():
    s, farm = store_with_answers([(1, "yes"), (2, "yes")])
    assert area_record(s, farm.cell_id, NIGHT) is None


def test_record_keeps_only_the_last_ten_and_ignores_tonight_and_not_sure_messages():
    s, farm = store_with_answers([(d, "no") for d in range(1, 11)] + [(d, "yes") for d in range(11, 16)])
    s.put_alert(alert(farm.farm_id, NIGHT))
    s.put_feedback(Feedback(farm.farm_id, NIGHT, "yes", AT))
    s.put_alert(alert(farm.farm_id, date(2025, 12, 1), kind="not_sure"))
    assert area_record(s, farm.cell_id, NIGHT) == (0, 10)


def test_record_pools_farms_in_the_same_cell_only():
    s, farm = store_with_answers([(1, "yes"), (2, "yes")])
    other = signed_up_farm(2)
    far = signed_up_farm(3, lat=30.21, lon=74.95)
    for f in (other, far):
        s.put_farm(f)
        s.put_alert(alert(f.farm_id, NIGHT - timedelta(days=3)))
        s.put_feedback(Feedback(f.farm_id, NIGHT - timedelta(days=3), "no", AT))
    assert area_record(s, farm.cell_id, NIGHT) == (2, 3)


def test_alert_shows_the_record_in_text_and_speech():
    a = assessment(1.0, 1.5, 2.0)
    hi = frost_alert(a, get_crop("mustard"), "hi", (7, 10))
    assert "पिछली 10 चेतावनियों में से 7" in hi.text and "पिछली 10" in hi.speech
    en = frost_alert(a, get_crop("mustard"), "en", (7, 10))
    assert "saw frost after 7 of the last 10 warnings" in en.text
    assert "last 10" not in frost_alert(a, get_crop("mustard"), "en").text


def test_nightly_alert_carries_the_area_record():
    s, _ = store_with_answers([(1, "yes"), (2, "yes"), (3, "no")])
    run = run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    assert run.report["alerts"] == 1
    assert "पिछली 3 चेतावनियों में से 2" in run.outgoing[0].payload["text"]
    json.dumps(run.report)

from datetime import UTC, datetime

from pipeline_fakes import NIGHT, NOW, fake_get_json, signed_up_farm

from common import telegram
from common.store import MemoryStore, farm_id_for
from common.telegram import Incoming
from handlers.bot_handler import handle
from handlers.fetch_score import fetch_score

CHAT = 555


def texts(out):
    return [o.payload.get("text") for o in out if o.method == "sendMessage"]


def buttons(out):
    markup = [o.payload.get("reply_markup") for o in out if o.method == "sendMessage"][-1] or {}
    return [b["callback_data"] for row in markup.get("inline_keyboard", []) for b in row]


def press(store, data, cid="cb"):
    return handle(Incoming(CHAT, callback_data=data, callback_id=cid), store, NOW)


def sign_up(store, lang="hi"):
    handle(Incoming(CHAT, text="/start"), store, NOW)
    press(store, f"lang:{lang}")
    press(store, "consent:yes")
    handle(Incoming(CHAT, location=(29.15, 75.72)), store, NOW)
    press(store, "crop:mustard")
    press(store, "sow:10")
    return press(store, "power:evening")


def test_full_sign_up_activates_the_farm_only_at_the_end():
    store = MemoryStore()
    out = handle(Incoming(CHAT, text="/start"), store, NOW)
    assert buttons(out) == ["lang:hi", "lang:pa", "lang:en"]
    press(store, "lang:en")
    farm = store.get_farm(farm_id_for(CHAT))
    assert farm.step == "consent" and not farm.active

    out = sign_up(store, "en")
    farm = store.get_farm(farm_id_for(CHAT))
    assert farm.ready and farm.active
    assert farm.cell_id == "29.25_75.75" and farm.crop == "mustard" and farm.sow_month == 10
    assert "All set" in texts(out)[0]
    assert store.active_farms() == [farm]


def test_declining_consent_keeps_nothing():
    store = MemoryStore()
    handle(Incoming(CHAT, text="/start"), store, NOW)
    press(store, "lang:hi")
    out = press(store, "consent:no")
    assert store.get_farm(farm_id_for(CHAT)) is None
    assert texts(out)


def test_location_outside_india_is_asked_again():
    store = MemoryStore()
    handle(Incoming(CHAT, text="/start"), store, NOW)
    press(store, "lang:en")
    press(store, "consent:yes")
    out = handle(Incoming(CHAT, location=(51.5, -0.1)), store, NOW)
    assert "outside India" in texts(out)[0]
    assert store.get_farm(farm_id_for(CHAT)).step == "location"


def test_old_buttons_and_free_text_repeat_the_open_question():
    store = MemoryStore()
    handle(Incoming(CHAT, text="/start"), store, NOW)
    press(store, "lang:en")
    out = press(store, "crop:mustard")  # crop asked later, not now
    assert buttons(out) == ["consent:yes", "consent:no"]
    out = handle(Incoming(CHAT, text="hello"), store, NOW)
    assert buttons(out) == ["consent:yes", "consent:no"]


def test_every_button_press_is_answered():
    store = MemoryStore()
    handle(Incoming(CHAT, text="/start"), store, NOW)
    out = press(store, "lang:hi", cid="xyz")
    assert out[0] == telegram.answer_callback("xyz")


def test_stop_start_and_delete():
    store = MemoryStore()
    sign_up(store)
    fid = farm_id_for(CHAT)
    handle(Incoming(CHAT, text="/stop"), store, NOW)
    assert not store.get_farm(fid).active and store.active_farms() == []
    handle(Incoming(CHAT, text="/start"), store, NOW)
    assert store.get_farm(fid).active
    handle(Incoming(CHAT, text="/delete"), store, NOW)
    assert store.get_farm(fid) is None


def test_status_before_and_after_the_evening_forecast():
    store = MemoryStore()
    sign_up(store, "en")
    out = handle(Incoming(CHAT, text="/status"), store, NOW)
    assert "isn't ready" in texts(out)[0]

    fetch_score(["29.25_75.75"], NIGHT, store, NOW, get_json=fake_get_json({(29.25, 75.75): -1.0}))
    out = handle(Incoming(CHAT, text="/status"), store, datetime(2026, 1, 10, 15, 0, tzinfo=UTC))
    assert "High frost risk" in texts(out)[0] and "3 of 3" in texts(out)[0]


def test_morning_answer_is_stored():
    store = MemoryStore()
    store.put_farm(signed_up_farm(CHAT))
    out = press(store, f"fb:{NIGHT.isoformat()}:yes")
    fb = store.get_feedback(farm_id_for(CHAT), NIGHT)
    assert fb is not None and fb.frost_seen == "yes"
    assert texts(out)


def test_parse_update_ignores_groups_and_reads_locations():
    private = {"message": {"chat": {"id": 1, "type": "private"}, "location": {"latitude": 29.1, "longitude": 75.7}}}
    assert telegram.parse_update(private).location == (29.1, 75.7)
    group = {"message": {"chat": {"id": -5, "type": "group"}, "text": "/start"}}
    assert telegram.parse_update(group) is None
    assert telegram.parse_update({"edited_message": {}}) is None


def test_webhook_secret_check():
    assert telegram.secret_ok({"x-telegram-bot-api-secret-token": "s3"}, "s3")
    assert not telegram.secret_ok({"X-Telegram-Bot-Api-Secret-Token": "nope"}, "s3")
    assert not telegram.secret_ok({}, "")


def test_punjabi_sign_up_uses_gurmukhi_and_every_text_key_exists():
    from common.bot_text import MONTHS, TEXT

    assert set(TEXT["pa"]) == set(TEXT["hi"]) == set(TEXT["en"])
    assert len(MONTHS["pa"]) == 12
    store = MemoryStore()
    out = sign_up(store, "pa")
    assert "ਸਰ੍ਹੋਂ" in texts(out)[0] and "ਅਕਤੂਬਰ" in texts(out)[0]
    assert store.get_farm(farm_id_for(CHAT)).lang == "pa"
    assert "ਅੱਜ ਰਾਤ" in texts(handle(Incoming(CHAT, text="/status"), store, NOW))[0]

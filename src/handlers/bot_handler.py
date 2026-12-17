"""Telegram webhook logic: sign-up, commands and morning answers. See PAALA_PLAN.md §7.

`handle` takes one parsed update and returns the Bot API calls to make. It reads and writes the store but sends
nothing itself, so the whole conversation is testable without a bot token. The Lambda wrapper comes with the AWS
work.

Sign-up: language → consent → field location → crop → sowing month → when they can irrigate → summary.
Alerts start only after consent and a finished sign-up.
"""

from __future__ import annotations

from datetime import date, datetime

from common import telegram
from common.bot_text import LANG_BUTTONS, LANG_PROMPT, MONTHS, POWER_WINDOWS, crop_name, t
from common.crops import CROPS, get_crop
from common.farm_risk import assess_farm, current_night
from common.grid import cell_id
from common.messages import LANGS, deg_text
from common.risk import Level
from common.store import Farm, Feedback, Store, farm_id_for, update
from common.telegram import Incoming, Outgoing, inline_keyboard, send_message
from common.why import why_text

# Rough box around India: a location outside it is almost certainly a mistake.
INDIA_LAT = (6.0, 37.5)
INDIA_LON = (68.0, 97.5)
FEEDBACK_VALUES = ("yes", "no", "unsure")


def in_india(lat: float, lon: float) -> bool:
    return INDIA_LAT[0] <= lat <= INDIA_LAT[1] and INDIA_LON[0] <= lon <= INDIA_LON[1]


# --- questions for each sign-up step ------------------------------------------------------------------------------


def ask(farm: Farm) -> Outgoing:
    lang, chat = farm.lang, farm.chat_id
    if farm.step == "lang":
        return send_message(chat, LANG_PROMPT, inline_keyboard([LANG_BUTTONS]))
    if farm.step == "consent":
        buttons = [[(t(lang, "agree"), "consent:yes"), (t(lang, "disagree"), "consent:no")]]
        return send_message(chat, t(lang, "consent"), inline_keyboard(buttons))
    if farm.step == "location":
        return send_message(chat, t(lang, "ask_location"), telegram.location_keyboard(t(lang, "location_button")))
    if farm.step == "crop":
        rows = [[(crop_name(lang, k), f"crop:{k}")] for k in CROPS]
        return send_message(chat, t(lang, "ask_crop"), inline_keyboard(rows))
    if farm.step == "sow":
        names = MONTHS[lang]
        rows = [[(names[m - 1], f"sow:{m}") for m in range(r, r + 3)] for r in (1, 4, 7, 10)]
        return send_message(chat, t(lang, "ask_sow"), inline_keyboard(rows))
    if farm.step == "power":
        rows = [[(t(lang, f"power_{p}"), f"power:{p}")] for p in POWER_WINDOWS]
        return send_message(chat, t(lang, "ask_power"), inline_keyboard(rows))
    return send_message(chat, t(lang, "help"))


def finish(farm: Farm) -> Outgoing:
    assert farm.crop is not None and farm.sow_month is not None
    text = t(farm.lang, "done", crop=crop_name(farm.lang, farm.crop), month=MONTHS[farm.lang][farm.sow_month - 1])
    return send_message(farm.chat_id, text, telegram.remove_keyboard())


# --- commands ------------------------------------------------------------------------------------------------------


def status_text(farm: Farm, store: Store, now: datetime) -> str:
    lang = farm.lang
    cn = store.get_cell_night(farm.cell_id or "", current_night(now))
    if cn is None or not cn.models:
        return t(lang, "status_pending")
    a = assess_farm(farm, cn)
    if a.not_sure:
        head = t(lang, "status_not_sure")
    else:
        head = t(lang, {Level.NONE: "status_none", Level.MEDIUM: "status_medium", Level.HIGH: "status_high"}[a.level])
    detail = t(
        lang,
        "status_detail",
        agreeing=a.agreeing,
        n_models=a.n_models,
        t=deg_text(a.tmin_median) if a.tmin_median is not None else "?",
    )
    return f"{head} {detail}"


def start(farm: Farm | None, inc: Incoming) -> tuple[Farm, list[Outgoing]]:
    if farm is not None and farm.ready:
        farm = update(farm, active=True)
        return farm, [send_message(farm.chat_id, t(farm.lang, "resumed"))]
    lang = "en" if (inc.language_code or "").startswith("en") else "hi"
    farm = Farm(farm_id=farm_id_for(inc.chat_id), chat_id=inc.chat_id, lang=lang, step="lang")
    return farm, [ask(farm)]


# --- answers to sign-up questions -----------------------------------------------------------------------------------


def parse_feedback(data: str) -> tuple[date, str] | None:
    """Morning answer buttons carry `fb:<night>:<yes|no|unsure>`."""
    key, _, rest = data.partition(":")
    night_s, _, answer = rest.partition(":")
    if key != "fb" or answer not in FEEDBACK_VALUES:
        return None
    try:
        return date.fromisoformat(night_s), answer
    except ValueError:
        return None


def on_callback(farm: Farm, data: str, now: datetime) -> tuple[Farm | None, list[Outgoing]]:
    """Sign-up button presses. Returns the updated farm (None = delete it) and the replies."""
    key, _, value = data.partition(":")
    lang = farm.lang

    expected = {"lang": "lang", "consent": "consent", "crop": "crop", "sow": "sow", "power": "power"}
    if expected.get(key) != farm.step:
        return farm, [ask(farm)]  # an old button; ask the current question again

    if key == "lang" and value in LANGS:
        farm = update(farm, lang=value, step="consent")
    elif key == "consent":
        if value != "yes":
            return None, [send_message(farm.chat_id, t(lang, "declined"), telegram.remove_keyboard())]
        farm = update(farm, consent_at=now, step="location")
    elif key == "crop" and value in CROPS:
        farm = update(farm, crop=value, step="sow")
    elif key == "sow" and value.isdigit() and 1 <= int(value) <= 12:
        farm = update(farm, sow_month=int(value), step="power")
    elif key == "power" and value in POWER_WINDOWS:
        farm = update(farm, power_window=value, step="done", active=True)
        return farm, [finish(farm)]
    return farm, [ask(farm)]


def on_location(farm: Farm, lat: float, lon: float) -> tuple[Farm, list[Outgoing]]:
    if farm.step != "location":
        if farm.ready:  # moving the field after sign-up is allowed
            farm = update(farm, lat=lat, lon=lon, cell_id=cell_id(lat, lon))
            return farm, [send_message(farm.chat_id, t(farm.lang, "resumed"))]
        return farm, [ask(farm)]
    if not in_india(lat, lon):
        return farm, [send_message(farm.chat_id, t(farm.lang, "outside")), ask(farm)]
    farm = update(farm, lat=lat, lon=lon, cell_id=cell_id(lat, lon), step="crop")
    return farm, [send_message(farm.chat_id, "📍 ✓", telegram.remove_keyboard()), ask(farm)]


# --- entry point ---------------------------------------------------------------------------------------------------


def handle(inc: Incoming, store: Store, now: datetime) -> list[Outgoing]:
    """One update in, the replies out. `now` is timezone-aware."""
    fid = farm_id_for(inc.chat_id)
    farm = store.get_farm(fid)
    out: list[Outgoing] = []
    if inc.callback_id:
        out.append(telegram.answer_callback(inc.callback_id))

    command = (inc.text or "").split()[0].split("@")[0].lower() if inc.text and inc.text.startswith("/") else None

    if command == "/start" or farm is None:  # any first message starts sign-up
        farm, replies = start(farm, inc)
        store.put_farm(farm)
        return out + replies

    if command == "/delete":
        store.delete_farm(fid)
        return out + [send_message(inc.chat_id, t(farm.lang, "deleted"), telegram.remove_keyboard())]
    if command == "/stop":
        store.put_farm(update(farm, active=False))
        return out + [send_message(inc.chat_id, t(farm.lang, "stopped"))]
    if command == "/status":
        if not farm.ready:
            return out + [send_message(inc.chat_id, t(farm.lang, "not_ready"))]
        return out + [send_message(inc.chat_id, status_text(farm, store, now))]
    if command == "/why":
        if not farm.ready:
            return out + [send_message(inc.chat_id, t(farm.lang, "not_ready"))]
        cn = store.get_cell_night(farm.cell_id or "", current_night(now))
        if cn is None or not cn.models:
            return out + [send_message(inc.chat_id, t(farm.lang, "status_pending"))]
        a = assess_farm(farm, cn)
        text = why_text(a, cn.models, get_crop(farm.crop or ""), farm.lang, farm.offset)
        return out + [send_message(inc.chat_id, text)]
    if command == "/help":
        return out + [send_message(inc.chat_id, t(farm.lang, "help"))]

    if inc.callback_data and (fb := parse_feedback(inc.callback_data)):
        store.put_feedback(Feedback(fid, fb[0], fb[1], now))
        return out + [send_message(inc.chat_id, t(farm.lang, "feedback_thanks"))]
    if inc.callback_data:
        new_farm, replies = on_callback(farm, inc.callback_data, now)
        if new_farm is None:
            store.delete_farm(fid)
        else:
            store.put_farm(new_farm)
        return out + replies

    if inc.location:
        farm, replies = on_location(farm, *inc.location)
        store.put_farm(farm)
        return out + replies

    # Free text: repeat the open question, or the command list once signed up.
    return out + [ask(farm)]

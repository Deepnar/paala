"""Morning follow-up: after an alert night, ask "did you see frost?". Answers are stored only (PAALA_PLAN.md §7)."""

from __future__ import annotations

from datetime import date

from common.alerts import Kind
from common.bot_text import t
from common.store import Store
from common.telegram import Outgoing, inline_keyboard, send_message


def morning_asks(store: Store, night_date: date) -> list[Outgoing]:
    """One question per active farm that got a frost alert for `night_date` and hasn't answered yet."""
    out = []
    for rec in store.alerts_on(night_date):
        if rec.kind != Kind.ALERT.value or store.get_feedback(rec.farm_id, night_date) is not None:
            continue
        farm = store.get_farm(rec.farm_id)
        if farm is None or not farm.active:
            continue
        night = night_date.isoformat()
        buttons = [[(t(farm.lang, a), f"fb:{night}:{a}") for a in ("yes", "no", "unsure")]]
        out.append(send_message(farm.chat_id, t(farm.lang, "morning"), inline_keyboard(buttons)))
    return out

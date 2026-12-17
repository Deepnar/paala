"""Telegram Bot API shapes: reading webhook updates and building the calls Paala makes. No network here.

Handlers return a list of `Outgoing` calls; whatever runs them (the Lambda, or a local dry run that prints them)
decides how they are sent. That keeps every bot decision testable without a bot token.
"""

from __future__ import annotations

import hmac
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"


@dataclass(frozen=True)
class Incoming:
    chat_id: int
    text: str | None = None
    location: tuple[float, float] | None = None  # (lat, lon)
    callback_data: str | None = None
    callback_id: str | None = None
    language_code: str | None = None


@dataclass(frozen=True)
class Outgoing:
    method: str  # Bot API method, e.g. sendMessage
    payload: Mapping[str, object] = field(default_factory=dict)


def parse_update(update: Mapping) -> Incoming | None:
    """The parts of an update Paala uses. None for updates it ignores (edits, channel posts, groups)."""
    if cq := update.get("callback_query"):
        msg = cq.get("message") or {}
        chat = msg.get("chat") or {}
        if chat.get("type", "private") != "private" or "id" not in chat:
            return None
        return Incoming(
            chat_id=chat["id"],
            callback_data=cq.get("data"),
            callback_id=cq.get("id"),
            language_code=(cq.get("from") or {}).get("language_code"),
        )
    msg = update.get("message")
    if not msg:
        return None
    chat = msg.get("chat") or {}
    if chat.get("type") != "private" or "id" not in chat:
        return None
    loc = msg.get("location")
    return Incoming(
        chat_id=chat["id"],
        text=(msg.get("text") or "").strip() or None,
        location=(loc["latitude"], loc["longitude"]) if loc else None,
        language_code=(msg.get("from") or {}).get("language_code"),
    )


def secret_ok(headers: Mapping[str, str], secret: str) -> bool:
    """Telegram echoes the webhook secret in a header; compare in constant time, header name case-insensitively."""
    got = next((v for k, v in headers.items() if k.lower() == SECRET_HEADER.lower()), "")
    return bool(secret) and hmac.compare_digest(got.encode(), secret.encode())


Button = tuple[str, str]  # (label, callback data)


def inline_keyboard(rows: Sequence[Sequence[Button]]) -> dict:
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}


def location_keyboard(label: str) -> dict:
    return {
        "keyboard": [[{"text": label, "request_location": True}]],
        "resize_keyboard": True,
        "one_time_keyboard": True,
    }


def send_message(chat_id: int, text: str, reply_markup: dict | None = None) -> Outgoing:
    payload: dict[str, object] = {"chat_id": chat_id, "text": text}
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    return Outgoing("sendMessage", payload)


def remove_keyboard() -> dict:
    return {"remove_keyboard": True}


def answer_callback(callback_id: str) -> Outgoing:
    return Outgoing("answerCallbackQuery", {"callback_query_id": callback_id})

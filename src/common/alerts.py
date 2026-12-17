"""Per-farm alert decision: who hears from Paala tonight. Pure, no I/O.

Most nights Paala says nothing. An alert needs a sensitive crop stage and at least MEDIUM risk, and is capped at one
per night and three per rolling week (a HIGH night overrides the weekly cap).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from common import config
from common.risk import Assessment, Level


class Kind(StrEnum):
    ALERT = "alert"
    NOT_SURE = "not_sure"


@dataclass(frozen=True)
class Decision:
    kind: Kind | None  # None = stay silent
    reason: str


def alerts_in_last_week(night_date: date, past_alert_nights: Iterable[date]) -> int:
    """Alerts on the 6 nights before `night_date` (tonight would be the 7th)."""
    first = night_date - timedelta(days=6)
    return sum(1 for d in set(past_alert_nights) if first <= d < night_date)


def decide(
    a: Assessment,
    *,
    sensitive: bool,
    active: bool,
    night_date: date,
    past_alert_nights: Iterable[date] = (),
    sent_tonight: int = 0,
) -> Decision:
    if not active:
        return Decision(None, "stopped")
    if not sensitive:
        return Decision(None, "crop_not_sensitive")
    if sent_tonight >= config.MAX_ALERTS_PER_NIGHT:
        return Decision(None, "already_sent_tonight")

    if a.not_sure:
        coldest = min(a.ground_est.values(), default=None)
        if coldest is not None and coldest <= a.crit_c + config.NOT_SURE_MARGIN_C:
            return Decision(Kind.NOT_SURE, ",".join(a.not_sure_reasons))
        if coldest is None:
            return Decision(Kind.NOT_SURE, ",".join(a.not_sure_reasons) or "no_forecast")
        return Decision(None, "not_sure_but_warm")

    if a.level is Level.NONE:
        return Decision(None, "no_risk")
    if a.level is not Level.HIGH and alerts_in_last_week(night_date, past_alert_nights) >= config.MAX_ALERTS_PER_WEEK:
        return Decision(None, "weekly_cap")
    return Decision(Kind.ALERT, a.level.name.lower())

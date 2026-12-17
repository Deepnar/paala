"""Step 3 of the nightly run: for each farm, decide whether to speak tonight and what to say.

Builds the text alert and records it. Sending and the Hindi voice note are done by whoever runs the returned calls,
so this stays testable. The alert keeps its `speech` text for the voice step.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from common.alerts import Decision, Kind, decide
from common.crops import get_crop, is_sensitive
from common.farm_risk import assess_farm, run_age_hours
from common.messages import frost_alert, not_sure
from common.store import AlertRecord, Farm, Store
from common.telegram import Outgoing, send_message
from common.track_record import area_record


@dataclass(frozen=True)
class NotifyResult:
    farm_id: str
    decision: Decision
    level: str | None
    outgoing: tuple[Outgoing, ...] = ()

    def summary(self) -> dict:
        """What the run report needs, with no farm or chat id, so it can pass through Step Functions and logs."""
        return {"kind": self.decision.kind.value if self.decision.kind else "silent", "reason": self.decision.reason}


def notify_farm(farm: Farm, store: Store, night_date: date, now: datetime) -> NotifyResult:
    if not farm.ready or farm.crop is None or farm.sow_month is None or farm.cell_id is None:
        return NotifyResult(farm.farm_id, Decision(None, "not_signed_up"), None)
    cn = store.get_cell_night(farm.cell_id, night_date)
    if cn is None:
        return NotifyResult(farm.farm_id, Decision(None, "no_forecast_stored"), None)

    a = assess_farm(farm, cn, run_age_h=run_age_hours(cn, now))
    past = [r for r in store.alerts_for(farm.farm_id) if r.kind == Kind.ALERT.value]
    d = decide(
        a,
        sensitive=is_sensitive(farm.crop, farm.sow_month, night_date.month),
        active=farm.active,
        night_date=night_date,
        past_alert_nights=[r.night_date for r in past if r.night_date != night_date],
        sent_tonight=sum(1 for r in store.alerts_for(farm.farm_id) if r.night_date == night_date),
    )
    level = a.level.name.lower()
    if d.kind is None:
        return NotifyResult(farm.farm_id, d, level)

    if d.kind is Kind.ALERT:
        msg = frost_alert(a, get_crop(farm.crop), farm.lang, area_record(store, farm.cell_id, night_date))
    else:
        msg = not_sure(farm.lang)
    store.put_alert(AlertRecord(farm.farm_id, night_date, d.kind.value, level, msg.text, msg.speech))
    return NotifyResult(farm.farm_id, d, level, (send_message(farm.chat_id, msg.text),))

"""The area track record shown inside an alert: "farmers near you saw frost after 7 of the last 10 warnings".

It comes only from morning replies (PAALA_PLAN.md §1 Should, §7). A warning counts when a farmer in the same forecast
cell answered yes or no the next morning; "not sure" answers and unanswered warnings are left out. With fewer than
MIN_ANSWERS answers the line is not shown, because a record of one or two replies says nothing.
"""

from __future__ import annotations

from datetime import date

from common.alerts import Kind
from common.store import Store

LAST_N = 10
MIN_ANSWERS = 3


def area_record(store: Store, cell_id: str, before: date, last_n: int = LAST_N) -> tuple[int, int] | None:
    """(warnings followed by frost, warnings answered) over the last `last_n` answered warnings in the cell."""
    answered: list[tuple[date, str, bool]] = []
    for farm in store.farms_in_cell(cell_id):
        for rec in store.alerts_for(farm.farm_id):
            if rec.kind != Kind.ALERT.value or rec.night_date >= before:
                continue
            fb = store.get_feedback(farm.farm_id, rec.night_date)
            if fb is not None and fb.frost_seen in ("yes", "no"):
                answered.append((rec.night_date, farm.farm_id, fb.frost_seen == "yes"))
    answered.sort(reverse=True)
    recent = answered[:last_n]
    if len(recent) < MIN_ANSWERS:
        return None
    return sum(1 for *_, seen in recent if seen), len(recent)

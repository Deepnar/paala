"""The nightly run end to end, as plain function calls: plan → fetch and score → notify → summarise.

On AWS each step is its own Lambda inside a Step Functions state machine; locally (and in tests) this runs them in
order against any `Store`. Nothing is sent: the result lists the Bot API calls to make.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from common import openmeteo
from common.openmeteo import GetJson
from common.store import Store
from common.telegram import Outgoing
from handlers.fetch_score import fetch_score
from handlers.notify import NotifyResult, notify_farm
from handlers.planner import plan
from handlers.summarise import run_report


@dataclass(frozen=True)
class NightRun:
    report: dict
    results: tuple[NotifyResult, ...]

    @property
    def outgoing(self) -> list[Outgoing]:
        return [o for r in self.results for o in r.outgoing]


def run_night(store: Store, night_date: date, now: datetime, get_json: GetJson = openmeteo.http_get_json) -> NightRun:
    cells = [c["cell_id"] for c in plan(store)]
    fetched = fetch_score(cells, night_date, store, now, get_json=get_json)
    results = tuple(notify_farm(f, store, night_date, now) for f in store.active_farms())
    return NightRun(run_report(night_date, fetched, [r.summary() for r in results], now), results)

"""Records Paala keeps, and the storage interface the handlers use. See PAALA_PLAN.md §6.

The handlers only talk to `Store`. `MemoryStore` backs the tests and local dry runs; a DynamoDB store with the same
methods comes with the AWS work. Nothing here sends messages or calls the network.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from typing import Protocol

from common.risk import ModelFeatures


def farm_id_for(chat_id: int) -> str:
    """Stable id for a Telegram chat. The raw chat id is still stored, because replies need it."""
    return hashlib.sha256(f"telegram:{chat_id}".encode()).hexdigest()[:20]


@dataclass(frozen=True)
class Farm:
    farm_id: str
    chat_id: int
    lang: str = "hi"
    step: str = "lang"  # onboarding step still to answer; "done" once sign-up is complete
    lat: float | None = None
    lon: float | None = None
    cell_id: str | None = None
    crop: str | None = None
    sow_month: int | None = None
    power_window: str | None = None  # when the farmer can irrigate: evening / night / morning / none
    offset: float = 0.0  # learned farm offset, °C (deferred feature)
    consent_at: datetime | None = None
    active: bool = False  # receives alerts; true only after consent and a finished sign-up

    @property
    def ready(self) -> bool:
        return (
            self.step == "done"
            and self.consent_at is not None
            and self.cell_id is not None
            and self.crop is not None
            and self.sow_month is not None
        )


@dataclass(frozen=True)
class CellNight:
    """One forecast cell's model features for one night, shared by every farm in the cell."""

    cell_id: str
    night_date: date
    run_time: datetime | None
    models: Mapping[str, ModelFeatures]
    fetched_at: datetime


@dataclass(frozen=True)
class AlertRecord:
    farm_id: str
    night_date: date
    kind: str  # "alert" or "not_sure"
    level: str
    text: str
    speech: str
    sent_at: datetime | None = None
    message_id: int | None = None


@dataclass(frozen=True)
class Feedback:
    farm_id: str
    night_date: date
    frost_seen: str  # yes / no / unsure
    replied_at: datetime


class Store(Protocol):
    def get_farm(self, farm_id: str) -> Farm | None: ...
    def put_farm(self, farm: Farm) -> None: ...
    def delete_farm(self, farm_id: str) -> None: ...
    def active_farms(self) -> list[Farm]: ...
    def farms_in_cell(self, cell_id: str) -> list[Farm]: ...
    def put_cell_night(self, cn: CellNight) -> None: ...
    def get_cell_night(self, cell_id: str, night_date: date) -> CellNight | None: ...
    def put_alert(self, alert: AlertRecord) -> None: ...
    def alerts_for(self, farm_id: str) -> list[AlertRecord]: ...
    def alerts_on(self, night_date: date) -> list[AlertRecord]: ...
    def put_feedback(self, fb: Feedback) -> None: ...
    def get_feedback(self, farm_id: str, night_date: date) -> Feedback | None: ...


@dataclass
class MemoryStore:
    """In-memory store for tests and dry runs."""

    farms: dict[str, Farm] = field(default_factory=dict)
    cells: dict[tuple[str, date], CellNight] = field(default_factory=dict)
    alerts: dict[tuple[str, date], AlertRecord] = field(default_factory=dict)
    feedback: dict[tuple[str, date], Feedback] = field(default_factory=dict)

    def get_farm(self, farm_id: str) -> Farm | None:
        return self.farms.get(farm_id)

    def put_farm(self, farm: Farm) -> None:
        self.farms[farm.farm_id] = farm

    def delete_farm(self, farm_id: str) -> None:
        """Removes the farm and everything stored about it."""
        self.farms.pop(farm_id, None)
        for table in (self.alerts, self.feedback):
            for key in [k for k in table if k[0] == farm_id]:
                del table[key]

    def active_farms(self) -> list[Farm]:
        return sorted((f for f in self.farms.values() if f.active and f.ready), key=lambda f: f.farm_id)

    def farms_in_cell(self, cell_id: str) -> list[Farm]:
        return [f for f in self.active_farms() if f.cell_id == cell_id]

    def put_cell_night(self, cn: CellNight) -> None:
        self.cells[(cn.cell_id, cn.night_date)] = cn

    def get_cell_night(self, cell_id: str, night_date: date) -> CellNight | None:
        return self.cells.get((cell_id, night_date))

    def put_alert(self, alert: AlertRecord) -> None:
        self.alerts[(alert.farm_id, alert.night_date)] = alert

    def alerts_for(self, farm_id: str) -> list[AlertRecord]:
        return sorted((a for (f, _), a in self.alerts.items() if f == farm_id), key=lambda a: a.night_date)

    def alerts_on(self, night_date: date) -> list[AlertRecord]:
        return sorted((a for (_, d), a in self.alerts.items() if d == night_date), key=lambda a: a.farm_id)

    def put_feedback(self, fb: Feedback) -> None:
        self.feedback[(fb.farm_id, fb.night_date)] = fb

    def get_feedback(self, farm_id: str, night_date: date) -> Feedback | None:
        return self.feedback.get((farm_id, night_date))


def update(farm: Farm, **changes: object) -> Farm:
    return replace(farm, **changes)


def cells_of(farms: Iterable[Farm]) -> list[str]:
    return sorted({f.cell_id for f in farms if f.cell_id})

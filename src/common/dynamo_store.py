"""DynamoDB-backed `Store`, with the same methods as `MemoryStore`. See PAALA_PLAN.md §6 and template.yaml.

Tables (on-demand):
  Farms          PK farm_id                       GSI by_cell (cell_id)
  CellForecasts  PK cell_id, SK night             TTL expires_at (30 days)
  Alerts         PK farm_id, SK night             GSI by_night (night, farm_id)
  Feedback       PK farm_id, SK night

The boto3 table objects are passed in, so tests can use moto and nothing here reads credentials by itself.
DynamoDB keeps numbers as Decimal; floats go in as strings via Decimal and come back as float.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from common.risk import ModelFeatures
from common.store import AlertRecord, CellNight, Farm, Feedback

CELL_TTL_DAYS = 30


def _num(v: float | int | None) -> Decimal | None:
    return None if v is None else Decimal(str(v))


def _float(v: Any) -> float | None:
    return None if v is None else float(v)


def _int(v: Any) -> int | None:
    return None if v is None else int(v)


def _dt(v: str | None) -> datetime | None:
    return None if v is None else datetime.fromisoformat(v)


def _iso(v: datetime | None) -> str | None:
    return None if v is None else v.isoformat()


def _drop_none(d: dict[str, Any]) -> dict[str, Any]:
    """DynamoDB can't index a null GSI key, and absent attributes read back as None anyway."""
    return {k: v for k, v in d.items() if v is not None}


# --- Farms -------------------------------------------------------------------------------------------------------


def farm_item(f: Farm) -> dict[str, Any]:
    return _drop_none(
        {
            "farm_id": f.farm_id,
            "chat_id": f.chat_id,
            "lang": f.lang,
            "step": f.step,
            "lat": _num(f.lat),
            "lon": _num(f.lon),
            "cell_id": f.cell_id,
            "crop": f.crop,
            "sow_month": f.sow_month,
            "power_window": f.power_window,
            "offset": _num(f.offset),
            "consent_at": _iso(f.consent_at),
            "active": f.active,
        }
    )


def farm_from(item: Mapping[str, Any]) -> Farm:
    return Farm(
        farm_id=item["farm_id"],
        chat_id=int(item["chat_id"]),
        lang=item.get("lang", "hi"),
        step=item.get("step", "lang"),
        lat=_float(item.get("lat")),
        lon=_float(item.get("lon")),
        cell_id=item.get("cell_id"),
        crop=item.get("crop"),
        sow_month=_int(item.get("sow_month")),
        power_window=item.get("power_window"),
        offset=_float(item.get("offset")) or 0.0,
        consent_at=_dt(item.get("consent_at")),
        active=bool(item.get("active", False)),
    )


# --- Cell forecasts ----------------------------------------------------------------------------------------------


def _features_item(m: ModelFeatures) -> dict[str, Any]:
    return _drop_none(
        {
            "tmin": _num(m.tmin),
            "tmin_time": m.tmin_time.isoformat(),
            "cloud": _num(m.cloud),
            "wind": _num(m.wind),
            "dewgap": _num(m.dewgap),
            "rain_24h": _num(m.rain_24h),
        }
    )


def _features_from(model: str, item: Mapping[str, Any]) -> ModelFeatures:
    return ModelFeatures(
        model=model,
        tmin=float(item["tmin"]),
        tmin_time=datetime.fromisoformat(item["tmin_time"]),
        cloud=float(item["cloud"]),
        wind=float(item["wind"]),
        dewgap=float(item["dewgap"]),
        rain_24h=_float(item.get("rain_24h")),
    )


def cell_item(cn: CellNight) -> dict[str, Any]:
    expires = datetime.combine(cn.night_date + timedelta(days=CELL_TTL_DAYS), datetime.min.time())
    return _drop_none(
        {
            "cell_id": cn.cell_id,
            "night": cn.night_date.isoformat(),
            "run_time": _iso(cn.run_time),
            "fetched_at": cn.fetched_at.isoformat(),
            "models": {m: _features_item(f) for m, f in cn.models.items()},
            "expires_at": int(expires.timestamp()),
        }
    )


def cell_from(item: Mapping[str, Any]) -> CellNight:
    return CellNight(
        cell_id=item["cell_id"],
        night_date=date.fromisoformat(item["night"]),
        run_time=_dt(item.get("run_time")),
        models={m: _features_from(m, f) for m, f in (item.get("models") or {}).items()},
        fetched_at=datetime.fromisoformat(item["fetched_at"]),
    )


# --- Alerts and feedback -----------------------------------------------------------------------------------------


def alert_item(a: AlertRecord) -> dict[str, Any]:
    return _drop_none(
        {
            "farm_id": a.farm_id,
            "night": a.night_date.isoformat(),
            "kind": a.kind,
            "level": a.level,
            "text": a.text,
            "speech": a.speech,
            "sent_at": _iso(a.sent_at),
            "message_id": a.message_id,
        }
    )


def alert_from(item: Mapping[str, Any]) -> AlertRecord:
    return AlertRecord(
        farm_id=item["farm_id"],
        night_date=date.fromisoformat(item["night"]),
        kind=item["kind"],
        level=item["level"],
        text=item["text"],
        speech=item["speech"],
        sent_at=_dt(item.get("sent_at")),
        message_id=_int(item.get("message_id")),
    )


def feedback_item(fb: Feedback) -> dict[str, Any]:
    return {
        "farm_id": fb.farm_id,
        "night": fb.night_date.isoformat(),
        "frost_seen": fb.frost_seen,
        "replied_at": fb.replied_at.isoformat(),
    }


def feedback_from(item: Mapping[str, Any]) -> Feedback:
    return Feedback(
        farm_id=item["farm_id"],
        night_date=date.fromisoformat(item["night"]),
        frost_seen=item["frost_seen"],
        replied_at=datetime.fromisoformat(item["replied_at"]),
    )


# --- The store ---------------------------------------------------------------------------------------------------


def _all(call, **kwargs) -> list[dict]:
    """Follow LastEvaluatedKey through every page of a query or scan."""
    items: list[dict] = []
    while True:
        page = call(**kwargs)
        items.extend(page.get("Items", []))
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


@dataclass
class DynamoStore:
    """`Store` over four boto3 `Table` objects (boto3.resource("dynamodb").Table(name))."""

    farms: Any
    cells: Any
    alerts: Any
    feedback: Any

    @classmethod
    def from_names(cls, names: Mapping[str, str], resource: Any) -> DynamoStore:
        return cls(*(resource.Table(names[k]) for k in ("farms", "cells", "alerts", "feedback")))

    def get_farm(self, farm_id: str) -> Farm | None:
        item = self.farms.get_item(Key={"farm_id": farm_id}).get("Item")
        return farm_from(item) if item else None

    def put_farm(self, farm: Farm) -> None:
        self.farms.put_item(Item=farm_item(farm))

    def delete_farm(self, farm_id: str) -> None:
        """Removes the farm and everything stored about it."""
        from boto3.dynamodb.conditions import Key

        for table in (self.alerts, self.feedback):
            for item in _all(table.query, KeyConditionExpression=Key("farm_id").eq(farm_id)):
                table.delete_item(Key={"farm_id": farm_id, "night": item["night"]})
        self.farms.delete_item(Key={"farm_id": farm_id})

    def active_farms(self) -> list[Farm]:
        from boto3.dynamodb.conditions import Attr

        items = _all(self.farms.scan, FilterExpression=Attr("active").eq(True))
        return sorted((f for f in map(farm_from, items) if f.ready), key=lambda f: f.farm_id)

    def farms_in_cell(self, cell_id: str) -> list[Farm]:
        from boto3.dynamodb.conditions import Key

        items = _all(self.farms.query, IndexName="by_cell", KeyConditionExpression=Key("cell_id").eq(cell_id))
        return sorted((f for f in map(farm_from, items) if f.active and f.ready), key=lambda f: f.farm_id)

    def put_cell_night(self, cn: CellNight) -> None:
        self.cells.put_item(Item=cell_item(cn))

    def get_cell_night(self, cell_id: str, night_date: date) -> CellNight | None:
        item = self.cells.get_item(Key={"cell_id": cell_id, "night": night_date.isoformat()}).get("Item")
        return cell_from(item) if item else None

    def put_alert(self, alert: AlertRecord) -> None:
        self.alerts.put_item(Item=alert_item(alert))

    def alerts_for(self, farm_id: str) -> list[AlertRecord]:
        from boto3.dynamodb.conditions import Key

        items = _all(self.alerts.query, KeyConditionExpression=Key("farm_id").eq(farm_id))
        return sorted(map(alert_from, items), key=lambda a: a.night_date)

    def alerts_on(self, night_date: date) -> list[AlertRecord]:
        from boto3.dynamodb.conditions import Key

        items = _all(
            self.alerts.query, IndexName="by_night", KeyConditionExpression=Key("night").eq(night_date.isoformat())
        )
        return sorted(map(alert_from, items), key=lambda a: a.farm_id)

    def put_feedback(self, fb: Feedback) -> None:
        self.feedback.put_item(Item=feedback_item(fb))

    def get_feedback(self, farm_id: str, night_date: date) -> Feedback | None:
        item = self.feedback.get_item(Key={"farm_id": farm_id, "night": night_date.isoformat()}).get("Item")
        return feedback_from(item) if item else None

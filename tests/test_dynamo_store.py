"""DynamoStore against moto's DynamoDB, with the tables built from template.yaml's own definitions."""

from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import boto3
import pytest
import yaml
from moto import mock_aws
from pipeline_fakes import NIGHT, NOW, fake_get_json, signed_up_farm

from common.dynamo_store import DynamoStore
from common.store import AlertRecord, Feedback
from handlers.fetch_score import fetch_score
from handlers.nightly import run_night

TEMPLATE = Path(__file__).resolve().parents[1] / "template.yaml"
TABLES = {"farms": "FarmsTable", "cells": "CellForecastsTable", "alerts": "AlertsTable", "feedback": "FeedbackTable"}


class _CfnLoader(yaml.SafeLoader):
    pass


_CfnLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


def table_props() -> dict[str, dict]:
    doc = yaml.load(TEMPLATE.read_text(), Loader=_CfnLoader)
    return {k: doc["Resources"][r]["Properties"] for k, r in TABLES.items()}


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "testing")
    with mock_aws():
        ddb = boto3.resource("dynamodb")
        names = {}
        for key, props in table_props().items():
            name = f"paala-{key}"
            kwargs = {k: props[k] for k in ("AttributeDefinitions", "KeySchema", "BillingMode")}
            if "GlobalSecondaryIndexes" in props:
                kwargs["GlobalSecondaryIndexes"] = props["GlobalSecondaryIndexes"]
            ddb.create_table(TableName=name, **kwargs)
            names[key] = name
        yield DynamoStore.from_names(names, ddb)


def test_farm_round_trip_and_cell_index(store):
    f = signed_up_farm(1)
    store.put_farm(f)
    store.put_farm(replace(signed_up_farm(2), active=False))
    store.put_farm(signed_up_farm(3, lat=30.21, lon=74.95))
    assert store.get_farm(f.farm_id) == f
    assert [x.farm_id for x in store.farms_in_cell(f.cell_id)] == [f.farm_id]
    assert len(store.active_farms()) == 2
    assert store.get_farm("missing") is None


def test_cell_night_round_trip(store):
    fetch_score(["29.25_75.75"], NIGHT, store, NOW, get_json=fake_get_json({(29.25, 75.75): -1.0}))
    cn = store.get_cell_night("29.25_75.75", NIGHT)
    assert cn is not None and len(cn.models) == 3
    m = next(iter(cn.models.values()))
    assert isinstance(m.tmin, float) and m.tmin_time.date() == NIGHT + timedelta(days=1)
    item = store.cells.get_item(Key={"cell_id": "29.25_75.75", "night": NIGHT.isoformat()})["Item"]
    assert int(item["expires_at"]) > 0


def test_alerts_by_farm_and_by_night_and_delete(store):
    f = signed_up_farm(1)
    store.put_farm(f)
    for d in (date(2026, 1, 8), NIGHT):
        store.put_alert(AlertRecord(f.farm_id, d, "alert", "high", "t", "s", sent_at=NOW, message_id=5))
    store.put_feedback(Feedback(f.farm_id, NIGHT, "yes", NOW))
    assert [a.night_date for a in store.alerts_for(f.farm_id)] == [date(2026, 1, 8), NIGHT]
    assert store.alerts_on(NIGHT)[0].message_id == 5
    assert store.get_feedback(f.farm_id, NIGHT).frost_seen == "yes"
    store.delete_farm(f.farm_id)
    assert store.get_farm(f.farm_id) is None and store.alerts_for(f.farm_id) == []
    assert store.get_feedback(f.farm_id, NIGHT) is None


def test_nightly_run_on_dynamodb_sends_once(store):
    store.put_farm(signed_up_farm(1))
    cold = fake_get_json({(29.25, 75.75): -1.0})
    assert run_night(store, NIGHT, NOW, get_json=cold).report["alerts"] == 1
    assert run_night(store, NIGHT, NOW, get_json=cold).outgoing == []

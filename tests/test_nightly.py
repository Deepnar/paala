import json
from dataclasses import replace
from datetime import timedelta

from pipeline_fakes import NIGHT, NOW, fake_get_json, signed_up_farm

from common.alerts import Kind
from common.farm_risk import assess_farm
from common.store import MemoryStore
from handlers.morning import morning_asks
from handlers.nightly import run_night
from handlers.notify import notify_farm
from handlers.planner import plan
from handlers.summarise import tonight_map

COLD = {(29.25, 75.75): -1.0}  # Hisar cell: clear, calm, well below zero


def store_with(*farms):
    s = MemoryStore()
    for f in farms:
        s.put_farm(f)
    return s


def test_planner_lists_each_cell_once():
    s = store_with(signed_up_farm(1), signed_up_farm(2), signed_up_farm(3, lat=30.21, lon=74.95))
    assert [c["cell_id"] for c in plan(s)] == ["29.25_75.75", "30.25_75.00"]


def test_cold_night_alerts_and_warm_night_stays_silent():
    s = store_with(signed_up_farm(1), signed_up_farm(2, lat=30.21, lon=74.95))
    run = run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    assert run.report["alerts"] == 1 and run.report["silent"] == 1
    assert run.report["silent_reasons"] == {"no_risk": 1}
    assert len(run.outgoing) == 1 and "पाला चेतावनी" in run.outgoing[0].payload["text"]
    json.dumps(run.report)


def test_running_twice_sends_once():
    s = store_with(signed_up_farm(1))
    run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    again = run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    assert again.outgoing == [] and again.report["silent_reasons"] == {"already_sent_tonight": 1}


def test_crop_outside_its_sensitive_stage_is_not_alerted():
    s = store_with(replace(signed_up_farm(1), sow_month=5))
    run = run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    assert run.report["silent_reasons"] == {"crop_not_sensitive": 1}


def test_failed_fetch_is_reported_not_raised():
    def broken(url):
        raise TimeoutError

    s = store_with(signed_up_farm(1))
    run = run_night(s, NIGHT, NOW, get_json=broken)
    assert run.report["cells_failed"] == 1 and run.report["errors"] == {"TimeoutError": 1}
    assert run.report["silent_reasons"] == {"no_forecast_stored": 1}


def test_morning_asks_only_farms_that_were_alerted():
    s = store_with(signed_up_farm(1), signed_up_farm(2, lat=30.21, lon=74.95))
    run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    asks = morning_asks(s, NIGHT)
    assert len(asks) == 1 and asks[0].payload["chat_id"] == 1
    data = [b["callback_data"] for b in asks[0].payload["reply_markup"]["inline_keyboard"][0]]
    assert data == [f"fb:{NIGHT}:yes", f"fb:{NIGHT}:no", f"fb:{NIGHT}:unsure"]


def test_tonight_map_has_cells_but_no_farms():
    s = store_with(signed_up_farm(1))
    run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    doc = tonight_map(s.cells.values(), NIGHT)
    assert doc["cells"][0]["level"] == "high"
    text = json.dumps(doc)
    assert "chat" not in text and "farm" not in text
    assert doc["meta"]["night"] == NIGHT.isoformat()


def test_the_nights_own_run_is_not_stale_late_in_the_evening():
    s = store_with(signed_up_farm(1))
    late = NOW + timedelta(hours=8)  # 00:30 IST, 19 h after the 00 UTC run
    run = run_night(s, NIGHT, late, get_json=fake_get_json(COLD))
    assert run.report["not_sure"] == 0 and run.report["alerts"] == 1


def test_an_older_run_makes_the_night_not_sure():
    s = store_with(signed_up_farm(1))
    run_night(s, NIGHT, NOW, get_json=fake_get_json(COLD))
    cid = signed_up_farm(1).cell_id
    cn = s.get_cell_night(cid, NIGHT)
    s.put_cell_night(replace(cn, run_time=cn.run_time - timedelta(days=1)))  # yesterday's run
    stale = s.get_cell_night(cid, NIGHT)
    assert assess_farm(signed_up_farm(1), stale).not_sure_reasons == ("stale_run",)
    assert notify_farm(signed_up_farm(1), s, NIGHT, NOW).decision.kind is not Kind.ALERT

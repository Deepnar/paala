import json
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from conftest import PLANNING_RULES

from common import openmeteo
from common.grid import cell_center, cell_id, snap
from common.openmeteo import Point
from common.risk import Level, assess, model_features

FIXTURE = Path(__file__).parent / "fixtures" / "single_run_two_points.json"
NIGHT = date(2026, 12, 18)


def _query(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def test_single_run_url_uses_00utc_run_and_ms_wind():
    q = _query(openmeteo.single_run_url([Point(29.9, 73.9), Point(28.3, 75.0)], NIGHT))
    assert q["run"] == "2026-12-18T00:00"
    assert q["wind_speed_unit"] == "ms"
    assert q["latitude"] == "29.9000,28.3000"
    assert q["models"] == "ecmwf_ifs025,gfs_seamless,icon_seamless"
    assert q["timezone"] == "Asia/Kolkata"


def test_previous_runs_url_requests_previous_day1_columns():
    q = _query(openmeteo.previous_runs_url([Point(29.9, 73.9)], date(2025, 12, 1), date(2026, 2, 28)))
    assert "temperature_2m_previous_day1" in q["hourly"].split(",")
    assert q["start_date"] == "2025-12-01" and q["end_date"] == "2026-02-28"


def test_fetch_live_parses_multi_model_multi_point():
    doc = json.loads(FIXTURE.read_text())
    seen = []

    def fake_get(url):
        seen.append(url)
        return doc

    cells = openmeteo.fetch_live([Point(29.9, 73.9), Point(28.3, 75.0)], NIGHT, get_json=fake_get)
    assert len(seen) == 1
    assert len(cells) == 2
    c = cells[0]
    assert c.source == "single_run"
    assert c.run_time == datetime(2026, 12, 18, 0)
    assert set(c.series) == {"ecmwf_ifs025", "gfs_seamless", "icon_seamless"}
    assert c.series["icon_seamless"].temperature[40] is None


def test_fixture_runs_through_risk_rules():
    doc = json.loads(FIXTURE.read_text())
    cells = openmeteo.fetch_live([Point(0, 0)], NIGHT, get_json=lambda _: doc)
    cold = {m: model_features(m, s, NIGHT) for m, s in cells[0].series.items()}
    warm = {m: model_features(m, s, NIGHT) for m, s in cells[1].series.items()}
    assert assess(cold, crit_c=0.0, rules=PLANNING_RULES).level is Level.HIGH
    assert assess(warm, crit_c=0.0, rules=PLANNING_RULES).level is Level.NONE


def test_single_model_columns_have_no_suffix():
    doc = {"hourly": {"time": ["2026-12-18T18:00"], "temperature_2m": [3.0]}}
    c = openmeteo.parse_location(doc, ["gfs_seamless"], "forecast")
    assert c.series["gfs_seamless"].temperature == [3.0]


def test_model_without_data_is_skipped():
    doc = {"hourly": {"time": ["2026-12-18T18:00"], "temperature_2m_gfs_seamless": [None]}}
    c = openmeteo.parse_location(doc, ["gfs_seamless", "icon_seamless"], "forecast")
    assert c.series == {}


def test_era5_tmin():
    doc = {"daily": {"time": ["2026-01-01", "2026-01-02"], "temperature_2m_min": [1.5, None]}}
    got = openmeteo.fetch_era5_tmin(Point(0, 0), date(2026, 1, 1), date(2026, 1, 2), get_json=lambda _: doc)
    assert got == {date(2026, 1, 1): 1.5}


def test_cell_id_snaps_to_quarter_degree():
    assert snap(29.92) == 30.0
    assert cell_id(29.87, 75.62) == "29.75_75.50"
    assert cell_id(29.88, 75.63) == "30.00_75.75"
    assert cell_center("29.75_75.50") == (29.75, 75.5)


def test_daily_limit_fails_fast(monkeypatch):
    import io
    import urllib.error

    calls = []

    def boom(req, timeout):
        calls.append(req)
        raise urllib.error.HTTPError(
            req.full_url,
            429,
            "Too Many Requests",
            {"Retry-After": "47475"},
            io.BytesIO(b'{"error":true,"reason":"Daily API request limit exceeded."}'),
        )

    monkeypatch.setattr(openmeteo.urllib.request, "urlopen", boom)
    try:
        openmeteo.http_get_json("https://example.invalid")
    except openmeteo.RateLimited as exc:
        assert "Daily API request limit" in str(exc)
    else:
        raise AssertionError("expected RateLimited")
    assert len(calls) == 1

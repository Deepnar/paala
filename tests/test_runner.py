import json
from datetime import date, datetime, timedelta

from backtest import runner
from backtest.runner import LOCATIONS, Location, evaluate, method_nights, run
from backtest.truth import Truth
from common.openmeteo import CellForecast
from common.risk import HourlySeries

START = date(2025, 12, 1)
END = date(2026, 2, 28)


def long_series(night_tmins: dict[date, float], offset: float = 0.0) -> HourlySeries:
    """Hourly series over the whole test season; each night bottoms out at 06:00 the next morning."""
    t0 = datetime.combine(START, datetime.min.time())
    hours = ((END - START).days + 2) * 24
    times = [t0 + timedelta(hours=h) for h in range(hours)]
    temps = []
    for t in times:
        night = (t - timedelta(hours=18)).date()  # 18:00 D .. 17:00 D+1 belongs to night D
        base = night_tmins.get(night, 10.0) + offset
        dawn = datetime.combine(night + timedelta(days=1), datetime.min.time()) + timedelta(hours=6)
        temps.append(base + abs((t - dawn).total_seconds()) / 3600 * 0.6)
    n = len(times)
    return HourlySeries(times, temps, [x - 2 for x in temps], [5.0] * n, [1.0] * n, [0.0] * n)


def synthetic():
    nights = runner.nights_between(START, END)
    cold = {d: (0.5 if d.day % 9 == 0 else 8.0) for d in nights}
    fc = CellForecast(
        29.9,
        73.9,
        177.0,
        None,
        "previous_day1",
        {m: long_series(cold, off) for m, off in (("a", 0.0), ("b", 0.4), ("c", 0.8))},
    )
    # Truth: forecast cold nights were cold; one surprise frost night was missed by the forecast.
    obs = {d + timedelta(days=1): (1.0 if cold[d] < 5 else 9.0) for d in nights}
    obs[date(2026, 1, 5) + timedelta(days=1)] = -1.0
    return fc, Truth("reanalysis:ERA5", obs)


def test_evaluate_and_methods():
    fc, truth = synthetic()
    results = evaluate(fc, truth, runner.nights_between(START, END), crit_c=0.0)
    assert len(results) == (END - START).days + 1
    by = method_nights(results, runner.FROST_RISK_TMIN_C)
    paala = {n.outcome for n in by["paala"]}
    assert "hit" in paala and "miss" in paala
    assert len(by["persistence"]) == len(results) - 1


def test_run_produces_json_ready_report_with_replay():
    fc, truth = synthetic()
    loc = LOCATIONS[0]
    out = run("test", [loc], {loc.key: truth}, {loc.key: fc}, n_boot=100)
    json.dumps(out)
    assert out["meta"]["truth_kinds"] == ["reanalysis"]
    assert out["pooled"]["frost_risk"]["paala"]["events"] > 0
    hit, coldest = out["replays"]
    assert out["replay"] == hit
    assert hit["label"] == coldest["label"] == "historical replay"
    assert hit["role"] == "warned_and_frost" and hit["outcome"] == "hit"
    assert "पाला चेतावनी" in hit["alert_text"]["hi"] and "Frost warning" in hit["alert_text"]["en"]
    assert [m["model"] for m in hit["per_model"]] == ["a", "b", "c"]
    assert sum(m["frost"] for m in hit["per_model"]) == hit["models_agreeing"]
    assert coldest["role"] == "coldest" and coldest["night"] == "2026-01-05" and coldest["outcome"] == "miss"
    assert coldest["alert_text"] is None


def test_replays_show_one_card_when_the_coldest_night_was_a_hit():
    fc, truth = synthetic()
    truth = Truth(truth.source, {d: v for d, v in truth.tmin.items() if d != date(2026, 1, 6)})
    loc = LOCATIONS[0]
    out = run("test", [loc], {loc.key: truth}, {loc.key: fc}, n_boot=50)
    assert [r["role"] for r in out["replays"]] == ["warned_and_frost"]


def test_locations_without_data_are_skipped():
    fc, truth = synthetic()
    extra = Location("nowhere", "Nowhere", 0, 0)
    out = run("test", [LOCATIONS[0], extra], {LOCATIONS[0].key: truth}, {LOCATIONS[0].key: fc}, n_boot=50)
    assert list(out["locations"]) == [LOCATIONS[0].key]


def test_held_out_split_needs_final(tmp_path, capsys):
    assert runner.main(["--split", "test", "--out", str(tmp_path / "x.json")]) == 2
    assert "--final" in capsys.readouterr().err


def test_cache_wraps_fetcher(tmp_path):
    calls = []

    def get(url):
        calls.append(url)
        return {"u": url}

    c = runner.cached(get, tmp_path)
    assert c("http://x") == c("http://x") == {"u": "http://x"}
    assert calls == ["http://x"]


def test_model_nights_counts_each_models_contribution():
    fc, truth = synthetic()
    del fc.series["c"]  # a model missing from the archive
    results = evaluate(fc, truth, runner.nights_between(START, END), 0.0)
    counts = runner.model_nights(results)
    assert counts["a"] == counts["b"] == len(results)
    assert counts.get("c", 0) == 0
    assert set(runner.config.MODELS) <= set(counts)  # configured models always listed, even at zero


def test_tune_split_starts_where_the_previous_runs_archive_does():
    first_start = runner.SPLITS["tune"][0][0]
    assert first_start == date(2024, 1, 19)


def test_night_rows_hold_each_models_features_and_the_observation():
    fc, truth = synthetic()
    nights = runner.nights_between(START, END)
    rows = runner.night_rows(LOCATIONS[0], fc, truth, nights)
    assert len(rows) == len(evaluate(fc, truth, nights, 0.0))
    first = rows[0]
    assert first["location"] == LOCATIONS[0].key
    assert first["observed_tmin"] == truth.for_night(START)
    assert set(first["models"]) == {"a", "b", "c"}
    assert {"tmin", "cloud", "wind", "dewgap", "rain_24h", "tmin_time"} <= set(first["models"]["a"])
    json.dumps(rows)


def test_station_file_without_the_split_falls_back_to_era5(tmp_path, capsys):
    """A station file from the tune seasons must not silently drop a town from the test season (17 Dec bug)."""
    loc = LOCATIONS[0]
    tune_only = "".join(
        f'"42123099999","{(date(2024, 12, 1) + timedelta(days=i)).isoformat()}","30.2"\n' for i in range(90)
    )
    (tmp_path / f"{loc.key}.csv").write_text('"STATION","DATE","MIN"\n' + tune_only)
    era5 = {"time": [(START + timedelta(days=i)).isoformat() for i in range(91)], "temperature_2m_min": [3.0] * 91}

    def get_json(url):
        if "archive" in url:
            return {"daily": era5}
        return {"latitude": loc.lat, "longitude": loc.lon, "hourly": {"time": ["2025-12-01T00:00"]}}

    _, truths = runner.fetch_inputs("test", [loc], get_json, tmp_path)
    assert truths[loc.key].source == "reanalysis:ERA5"
    assert "using ERA5" in capsys.readouterr().err

    _, tune_truths = runner.fetch_inputs("tune", [loc], get_json, tmp_path)
    assert tune_truths[loc.key].is_station  # the same file still serves the tune winter it covers

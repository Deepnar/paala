import json
from datetime import date, datetime, timedelta

from backtest import tune
from common.risk import DEFAULT_RULES


def dump(warm_bias: float = 3.0, n_nights: int = 60) -> dict:
    """Station nights at one town where every model runs `warm_bias` °C warm on clear, calm nights."""
    start = date(2024, 12, 1)
    rows = []
    for i in range(n_nights):
        d = start + timedelta(days=i)
        observed = 0.5 if i % 6 == 0 else 8.0
        models = {
            m: {
                "tmin": observed + warm_bias + off,
                "tmin_time": datetime.combine(d + timedelta(days=1), datetime.min.time()).isoformat(timespec="minutes"),
                "cloud": 5.0,
                "wind": 1.0,
                "dewgap": 2.0,
                "rain_24h": 0.0,
            }
            for m, off in (("a", 0.0), ("b", 0.2), ("c", -0.2))
        }
        rows.append(
            {
                "location": "town",
                "night": d.isoformat(),
                "truth_source": "station:GSOD 1",
                "observed_tmin": observed,
                "persistence_tmin": None,
                "models": models,
            }
        )
    return {"split": "tune", "nights": rows}


def test_bias_is_the_median_forecast_error_per_model():
    nights = tune.load_nights(dump(warm_bias=3.0))
    assert tune.fit_bias(nights) == {"a": 3.0, "b": 3.2, "c": 2.8}


def test_reanalysis_nights_do_not_shape_the_bias():
    doc = dump(warm_bias=3.0)
    for row in doc["nights"]:
        row["truth_source"] = "reanalysis:ERA5"
    assert tune.fit_bias(tune.load_nights(doc)) == {}


def test_fit_beats_defaults_when_models_run_warm():
    nights = tune.load_nights(dump(warm_bias=6.0))
    rep = tune.report(nights)
    assert (rep["fitted_scores"]["csi"] or 0) > (rep["default_scores"]["csi"] or 0)
    assert rep["rules"]["model_bias_c"]["a"] == 6.0
    json.dumps(rep)


def test_tuner_refuses_other_splits(tmp_path):
    p = tmp_path / "n.json"
    p.write_text(json.dumps({"split": "test", "nights": []}))
    assert tune.main([str(p)]) == 2


def test_defaults_sit_on_the_grid():
    for key, values in tune.GRID.items():
        assert getattr(DEFAULT_RULES, key) in values


def test_report_scores_the_plain_baseline_on_the_same_nights():
    rep = tune.report(tune.load_nights(dump(warm_bias=6.0)))
    base = rep["baseline_tmin4_scores"]
    # Models run 6 °C warm, so no model gets near 4 °C on the 0.5 °C nights and the baseline misses them all.
    assert base["events"] == 10 and base["hits"] == 0
    assert rep["frost_risk_events_by_winter"]["2024-12-01..2025-02-28"] == 10


def test_bias_against_reanalysis_is_reported_apart_from_station_bias():
    doc = dump(warm_bias=3.0)
    for row in doc["nights"][:30]:
        row["truth_source"] = "reanalysis:ERA5"
        row["observed_tmin"] += 2.0
    nights = tune.load_nights(doc)
    assert tune.fit_bias(nights) == {"a": 3.0, "b": 3.2, "c": 2.8}
    assert tune.fit_bias(nights, station=False) == {"a": 1.0, "b": 1.2, "c": 0.8}

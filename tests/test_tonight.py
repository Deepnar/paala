from datetime import datetime

from conftest import NIGHT, make_series

import tonight
from common import config, openmeteo


def fake_live(models):
    def fetch(points, night_date, *a, **k):
        series = {m: make_series(8.0) for m in models}
        run = datetime.combine(NIGHT, datetime.min.time())
        return [openmeteo.CellForecast(29.875, 73.875, 170.0, run, "single_run", series)]

    return fetch


def test_live_check_passes_when_every_model_returns(monkeypatch, capsys):
    monkeypatch.setattr(openmeteo, "fetch_live", fake_live(config.MODELS))
    assert tonight.main(["--lat", "29.91", "--lon", "73.88", "--date", NIGHT.isoformat()]) == 0
    assert "WARNING" not in capsys.readouterr().err


def test_live_check_names_a_model_the_run_left_out(monkeypatch, capsys):
    monkeypatch.setattr(openmeteo, "fetch_live", fake_live(config.MODELS[:2]))
    assert tonight.main(["--lat", "29.91", "--lon", "73.88", "--date", NIGHT.isoformat()]) == 1
    assert config.MODELS[2] in capsys.readouterr().err


def test_live_check_keeps_the_nights_own_run_whatever_the_hour(monkeypatch, capsys):
    monkeypatch.setattr(openmeteo, "fetch_live", fake_live(config.MODELS))
    tonight.main(["--lat", "29.91", "--lon", "73.88", "--date", NIGHT.isoformat(), "--lang", "en"])
    assert "stale_run" not in capsys.readouterr().out

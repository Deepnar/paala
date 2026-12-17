from datetime import date

import pytest

from backtest.truth import Truth, f_to_c, load_station_csv, parse_gsod_csv, parse_meteostat_csv

GSOD = """"STATION","DATE","MIN","MIN_ATTRIBUTES"
"42123099999","2025-12-20"," 35.6","*"
"42123099999","2025-12-21","9999.9"," "
"42123099999","2025-12-22"," 32.0*",""
"""

METEOSTAT = """date,tavg,tmin,tmax
2025-12-20,10.1,1.4,19.0
2025-12-21,9.0,,18.0
"""


def test_f_to_c():
    assert f_to_c(32) == 0
    assert f_to_c(35.6) == pytest.approx(2.0)


def test_parse_gsod_skips_missing_and_converts():
    got = parse_gsod_csv(GSOD)
    assert got == {date(2025, 12, 20): 2.0, date(2025, 12, 22): 0.0}


def test_parse_meteostat():
    assert parse_meteostat_csv(METEOSTAT) == {date(2025, 12, 20): 1.4}


def test_load_station_csv_detects_format(tmp_path):
    g = tmp_path / "hisar.csv"
    g.write_text(GSOD)
    t = load_station_csv(g)
    assert t.is_station and t.source == "station:GSOD 42123099999"
    m = tmp_path / "agra.csv"
    m.write_text(METEOSTAT)
    assert load_station_csv(m).source == "station:Meteostat agra"
    bad = tmp_path / "x.csv"
    bad.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError):
        load_station_csv(bad)


def test_truth_for_night_uses_next_morning():
    t = Truth("reanalysis:ERA5", {date(2025, 12, 21): -0.5})
    assert t.for_night(date(2025, 12, 20)) == -0.5
    assert t.for_night(date(2025, 12, 21)) is None
    assert not t.is_station

from datetime import date

from backtest import gsod
from backtest.truth import parse_gsod_csv

HISTORY = """\
"USAF","WBAN","STATION NAME","CTRY","STATE","ICAO","LAT","LON","ELEV(M)","BEGIN","END"
"421230","99999","GANGANAGAR","IN","","","+29.917","+073.917","+0177.0","19730101","20261201"
"421240","99999","OLD NEARBY","IN","","","+29.910","+073.880","+0177.0","19730101","20101231"
"421310","99999","HISSAR","IN","","","+29.167","+075.733","+0221.0","19730101","20261201"
"999999","99999","NO POSITION","IN","","","","","","19730101","20261201"
"416400","99999","LAHORE CITY","PK","","","+31.550","+074.333","+0214.0","19730101","20261201"
"""


def test_parse_isd_history_keeps_country_and_valid_rows():
    st = gsod.parse_isd_history(HISTORY)
    assert [s.id for s in st] == ["42123099999", "42124099999", "42131099999"]
    assert st[0].begin == date(1973, 1, 1)


def test_nearest_station_needs_a_record_covering_the_period():
    st = gsod.parse_isd_history(HISTORY)
    s, km = gsod.nearest_station(st, 29.91, 73.88, date(2024, 1, 1), date(2025, 2, 28))
    assert s.name == "GANGANAGAR"  # the closer station closed in 2010
    assert km < 5
    assert gsod.nearest_station(st, 26.22, 78.18, date(2024, 1, 1), date(2025, 2, 28)) is None


def test_join_csvs_keeps_one_header_and_parses():
    y1 = '"STATION","DATE","MIN"\n"42123099999","2024-12-31","35.6"\n'
    y2 = '"STATION","DATE","MIN"\n"42123099999","2025-01-01","30.2*"\n'
    joined = gsod.join_csvs([y1, "", y2])
    assert joined.count("DATE") == 1
    days = parse_gsod_csv(joined)
    assert days[date(2024, 12, 31)] == 2.0
    assert days[date(2025, 1, 1)] == -1.0


def test_gsod_url():
    assert gsod.gsod_url("42123099999", 2025).endswith("/access/2025/42123099999.csv")

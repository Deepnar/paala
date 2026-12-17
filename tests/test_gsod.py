from datetime import date, timedelta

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


def test_candidates_drop_closed_stations_and_sort_by_distance():
    st = gsod.parse_isd_history(HISTORY)
    cands = gsod.candidates(st, 29.91, 73.88, date(2024, 1, 1))
    assert [s.name for s, _ in cands] == ["GANGANAGAR"]  # the closer station closed in 2010
    assert cands[0][1] < 5
    assert gsod.candidates(st, 26.22, 78.18, date(2024, 1, 1)) == []


def test_station_list_ending_before_the_season_end_is_not_a_reason_to_skip():
    # isd-history END can lag the daily files; this one says 2025-06-01 but its files reach March 2026.
    lagging = HISTORY.replace("20261201", "20250601")
    cands = gsod.candidates(gsod.parse_isd_history(lagging), 29.91, 73.88, date(2025, 12, 1))
    assert [s.name for s, _ in cands] == ["GANGANAGAR"]


NIGHTS = [date(2025, 12, 1) + timedelta(days=i) for i in range(10)]


def _days(n: int) -> dict:
    return {d + timedelta(days=1): 1.0 for d in NIGHTS[:n]}


def test_pick_station_takes_the_one_with_data_not_just_the_nearest():
    st = gsod.parse_isd_history(HISTORY)
    near, far = st[0], st[2]
    data = {near.id: {}, far.id: _days(9)}
    got = gsod.pick_station([(near, 1.0), (far, 30.0)], lambda s: data[s.id], [NIGHTS], 0.4)
    assert got is not None and got[0] is far and got[3] == [0.9]


def test_pick_station_prefers_nearest_on_equal_coverage_and_none_when_thin():
    st = gsod.parse_isd_history(HISTORY)
    near, far = st[0], st[2]
    both = gsod.pick_station([(near, 1.0), (far, 30.0)], lambda s: _days(8), [NIGHTS], 0.4)
    assert both[0] is near
    assert gsod.pick_station([(near, 1.0)], lambda s: _days(3), [NIGHTS], 0.4) is None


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


def test_describe_names_where_the_data_stops_and_which_split_has_none():
    st = gsod.Station("42123099999", "GANGANAGAR", 29.9, 73.9, date(1973, 1, 1), date(2025, 8, 1))
    days = {date(2025, 1, 1): 5.0, date(2025, 8, 7): 27.0}
    line = gsod.describe("Sri Ganganagar", st, 4.2, days, ["test", "tune"], [0.0, 1.0])
    assert "data ends 2025-08-07" in line
    assert "test 0%, tune 100%" in line
    assert "NOAA has nothing for test" in line
    full = gsod.describe("Hisar", st, 5.0, days, ["test", "tune"], [0.9, 1.0])
    assert "NOAA has nothing" not in full

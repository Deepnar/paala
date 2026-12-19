# Live checks: what Paala said, and what the stations saw

The backtest scores past winters. This page checks real recent nights the same way, as they happen. For each night,
`scripts/live_check.py` takes the forecast Paala had at 16:30 IST (the 00 UTC run of that day) and compares Paala's
call with the lowest air temperature that airport weather stations reported (METAR) between 18:00 and 09:00 IST.

```bash
PYTHONPATH=src python scripts/live_check.py --night 2026-12-18
```

Station temperatures are taken 2 m above the ground, as whole degrees. On a clear, calm night the crop surface can be
a few degrees colder than the station's reading. Hill airports (Kangra, Shimla, Bhuntar) report only during the day,
so their "low" can miss the coldest hours. The Obs column shows how many reports there were.

## Night of 18 Dec 2026 (mustard sown in October)

| Station | Paala at 16:30 | Each model's air low (°C) | Observed low (°C) | Obs |
|---|---|---|---|---|
| Amritsar (VIAR) | silent | ecmwf 8.8, gfs 9.8, icon 8.7 | 8 | 31 |
| Chandigarh (VICG) | silent | ecmwf 7.9, gfs 9.4, icon 8.9 | 6 | 15 |
| Delhi (VIDP) | silent | ecmwf 7.6, gfs 13.6, icon 7.4 | 9 | 31 |
| Jaipur (VIJP) | silent | ecmwf 10.9, gfs 10.2, icon 9.7 | 10 | 31 |
| Dehradun (VIDN) | silent | ecmwf 6.0, gfs 8.3, icon 7.1 | 6 | 13 |
| Kangra (VIGG) | silent | ecmwf 8.5, gfs 7.7, icon 9.3 | 7 | 4 |
| Shimla (VISM) | silent | ecmwf 6.4, gfs 7.8, icon 6.9 | 5 | 4 |
| Bhuntar (Kullu) (VIBR) | not sure | ecmwf -2.1, gfs 5.4, icon 8.3 | 4 | 3 |

What this shows:

- Paala stayed silent at 7 stations, and none of them came close to frost. These count as correct quiet nights.
- At Bhuntar the three models disagreed by about 10 °C, so Paala said "not sure" rather than guessing. The station's
  4 °C comes from 3 morning reports only, so the real low may have been colder.
- No frost happened at any of these stations. One night like this shows that Paala doesn't send false alarms. It
  can't show that Paala catches frost; only the backtest and more winter nights can.

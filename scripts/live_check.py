"""Check one recent night: what Paala said at 16:30 IST against what airport weather stations then reported.

The forecast is the same one the live run uses (the 00 UTC run of that day, from Open-Meteo Single Runs), so nothing
here knows more than Paala did at 16:30. The truth is the lowest METAR air temperature (2 m screen, whole °C) between
18:00 and 09:00 IST from aviationweather.gov. Hill airports close at night, so their "low" can miss the coldest hours;
the obs count column shows how many reports there were.

    PYTHONPATH=src python scripts/live_check.py --night 2026-12-18 --crop mustard --sow 10

Prints a Markdown table. Sends nothing, stores nothing. METAR is kept for about a week.
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from datetime import UTC, date, datetime, timedelta

from common import openmeteo
from common.farm_risk import assess_farm
from common.grid import cell_id
from common.store import Farm, MemoryStore
from handlers.fetch_score import fetch_score

# ICAO id -> (name, lat, lon): airports in and around the frost belt that publish METAR.
STATIONS: dict[str, tuple[str, float, float]] = {
    "VIAR": ("Amritsar", 31.707, 74.801),
    "VICG": ("Chandigarh", 30.677, 76.789),
    "VIDP": ("Delhi", 28.567, 77.117),
    "VIJP": ("Jaipur", 26.824, 75.812),
    "VIDN": ("Dehradun", 30.190, 78.180),
    "VIGG": ("Kangra", 32.165, 76.263),
    "VISM": ("Shimla", 31.082, 77.068),
    "VIBR": ("Bhuntar (Kullu)", 31.876, 77.154),
}
IST = timedelta(hours=5, minutes=30)
METAR_URL = "https://aviationweather.gov/api/data/metar?format=json&ids={ids}&hours={hours}"


def observed_lows(night: date, now: datetime) -> dict[str, tuple[float | None, int]]:
    start = datetime.combine(night, datetime.min.time()) + timedelta(hours=18) - IST  # 18:00 IST, as naive UTC
    end = start + timedelta(hours=15)  # 09:00 IST next morning
    hours = min(168, int((now.replace(tzinfo=None) - start).total_seconds() // 3600) + 2)
    url = METAR_URL.format(ids=",".join(STATIONS), hours=hours)
    req = urllib.request.Request(url, headers={"User-Agent": "paala-live-check"})
    with urllib.request.urlopen(req, timeout=30) as res:
        reports = json.load(res)
    out: dict[str, tuple[float | None, int]] = {}
    for icao in STATIONS:
        temps = [
            r["temp"]
            for r in reports
            if r.get("icaoId") == icao
            and r.get("temp") is not None
            and start <= datetime.fromisoformat(r["reportTime"].replace("Z", "")) <= end
        ]
        out[icao] = (min(temps) if temps else None, len(temps))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--night", type=date.fromisoformat, required=True, help="evening date, e.g. 2026-12-18")
    ap.add_argument("--crop", default="mustard")
    ap.add_argument("--sow", type=int, default=10, help="sowing month")
    args = ap.parse_args()

    now = datetime.now(UTC)
    store = MemoryStore()
    cells = {icao: cell_id(lat, lon) for icao, (_, lat, lon) in STATIONS.items()}
    fetch_score(sorted(set(cells.values())), args.night, store, now, openmeteo.http_get_json)
    lows = observed_lows(args.night, now)

    print(f"Night of {args.night}, crop {args.crop} sown in month {args.sow}\n")
    print("| Station | Paala at 16:30 | Each model's air low (°C) | Observed low (°C) | Obs |")
    print("|---|---|---|---|---|")
    for icao, (name, lat, lon) in STATIONS.items():
        cn = store.get_cell_night(cells[icao], args.night)
        low, n = lows[icao]
        if cn is None or not cn.models:
            said, models = "no forecast", "-"
        else:
            farm = Farm(
                "check",
                0,
                step="done",
                lat=lat,
                lon=lon,
                cell_id=cells[icao],
                crop=args.crop,
                sow_month=args.sow,
                consent_at=now,
                active=True,
            )
            a = assess_farm(farm, cn)
            said = "not sure" if a.not_sure else ("silent" if a.level.name == "NONE" else a.level.name.lower())
            models = ", ".join(f"{m.split('_')[0]} {f.tmin:.1f}" for m, f in sorted(cn.models.items()))
        print(f"| {name} ({icao}) | {said} | {models} | {'-' if low is None else f'{low:g}'} | {n} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

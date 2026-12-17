"""Write a clearly synthetic "tonight" map so the dashboard's map can be built before the nightly run exists.

The made-up night has a cold, clear pocket over the north-west plains and cloud to the east. It goes through the
same scoring as a real night (`handlers.summarise.tonight_map`), is marked `"sample": true`, and the dashboard shows
a banner over it.

    PYTHONPATH=src python scripts/make_sample_tonight.py web/public/sample-tonight.json
"""

from __future__ import annotations

import json
import math
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from backtest.runner import LOCATIONS
from common.grid import cell_id
from common.risk import ModelFeatures
from common.store import CellNight
from handlers.summarise import tonight_map

NIGHT = date(2026, 12, 18)
LAT = (26.0, 32.5)
LON = (73.0, 79.0)
OFFSETS = (("ecmwf_ifs025", 0.0), ("gfs_seamless", 0.8), ("icon_seamless", -0.5))


def field(lat: float, lon: float) -> tuple[float, float, float]:
    """Made-up Tmin, cloud and wind: coldest around 30N 75E, cloud building to the south-east."""
    d = math.hypot((lat - 30.0) / 1.8, (lon - 75.2) / 2.2)
    tmin = 0.8 + 3.2 * d + 0.6 * math.sin(lat * 3.1) * math.cos(lon * 2.3)
    cloud = max(0.0, min(100.0, 12 + 30 * (lon - 76.5) - 10 * (lat - 28.5)))
    wind = 0.8 + 0.25 * d
    return tmin, cloud, wind


def main(out: Path) -> None:
    rng = random.Random(7)
    coldest = datetime.combine(NIGHT + timedelta(days=1), datetime.min.time()) + timedelta(hours=6)
    cells = []
    steps_lat = round((LAT[1] - LAT[0]) / 0.25)
    steps_lon = round((LON[1] - LON[0]) / 0.25)
    for i in range(steps_lat + 1):
        for j in range(steps_lon + 1):
            lat, lon = LAT[0] + 0.25 * i, LON[0] + 0.25 * j
            tmin, cloud, wind = field(lat, lon)
            # In the far south-east one model runs much colder than the others, so those cells read "not sure".
            split = 5.0 if lat < 27.0 and lon > 77.5 else 0.0
            models = {
                m: ModelFeatures(
                    m,
                    tmin + off - (split if m == "gfs_seamless" else 0) + rng.gauss(0, 0.5),
                    coldest,
                    cloud,
                    wind,
                    2.0,
                    0.0,
                )
                for m, off in OFFSETS
            }
            cells.append(CellNight(cell_id(lat, lon), NIGHT, None, models, coldest))
    doc = tonight_map(cells, NIGHT, note="Synthetic night for building the map. Not a forecast.")
    doc["meta"]["sample"] = True
    towns = {cell_id(loc.lat, loc.lon): loc for loc in LOCATIONS}
    doc["towns"] = [{"name": loc.name, "lat": loc.lat, "lon": loc.lon, "cell_id": cid} for cid, loc in towns.items()]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
    levels = [c["level"] + ("?" if c["not_sure"] else "") for c in doc["cells"]]
    print(f"wrote {out}: {len(cells)} cells", {k: levels.count(k) for k in sorted(set(levels))})


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "web/public/sample-tonight.json"))

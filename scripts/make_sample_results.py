"""Write clearly synthetic backtest results so the dashboard can be built before real data exists.

The file is marked `"sample": true`, uses made-up place names, and the dashboard shows a banner over it.
It is never used for any claim about Paala's accuracy.

    PYTHONPATH=src python scripts/make_sample_results.py web/public/sample-results.json
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from backtest.runner import Location, nights_between, run
from backtest.truth import Truth
from common.openmeteo import CellForecast
from common.risk import HourlySeries

START, END = date(2025, 12, 1), date(2026, 2, 28)
OFFSETS = (("ecmwf_ifs025", 0.0), ("gfs_seamless", 0.7), ("icon_seamless", -0.4))


def series(base: dict[date, float], noise: random.Random, offset: float) -> HourlySeries:
    t0 = datetime.combine(START, datetime.min.time())
    times = [t0 + timedelta(hours=h) for h in range(((END - START).days + 2) * 24)]
    temps, clouds = [], []
    for t in times:
        night = (t - timedelta(hours=18)).date()
        dawn = datetime.combine(night + timedelta(days=1), datetime.min.time()) + timedelta(hours=6)
        temps.append(base.get(night, 8.0) + offset + abs((t - dawn).total_seconds()) / 3600 * 0.6)
        clouds.append(20.0 if base.get(night, 8.0) < 4 else 50.0)
    n = len(times)
    winds = [noise.uniform(0.8, 2.5) for _ in range(n)]
    return HourlySeries(times, temps, [x - 2 for x in temps], clouds, winds, [0.0] * n)


def main(out: Path) -> None:
    rng = random.Random(42)
    nights = nights_between(START, END)
    locs = [Location("sample_a", "Sample town A", 29.0, 74.0), Location("sample_b", "Sample town B", 27.0, 78.0)]
    forecasts, truths = {}, {}
    for loc in locs:
        base = {d: rng.gauss(5.5, 3.0) for d in nights}
        forecasts[loc.key] = CellForecast(
            loc.lat,
            loc.lon,
            None,
            None,
            "previous_day1",
            {
                m: series(base, rng, off)
                for m, off in (("ecmwf_ifs025", 0.0), ("gfs_seamless", 0.7), ("icon_seamless", -0.4))
            },
        )
        truths[loc.key] = Truth("reanalysis:ERA5", {d + timedelta(days=1): base[d] + rng.gauss(0, 1.8) for d in nights})
    result = run("test", locs, truths, forecasts, n_boot=500)
    result["meta"]["sample"] = True
    result["meta"]["note"] = "Synthetic data for building the dashboard. Not real results."
    result["meta"]["generated_at"] = "sample"
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False))
    print(f"wrote {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

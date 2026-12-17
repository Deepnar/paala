"""Download NOAA GSOD station minima for the backtest towns into data/stations/<key>.csv.

Run on a laptop (NOAA is not reachable from the cloud session), then score against stations instead of ERA5:

    PYTHONPATH=src python scripts/fetch_gsod.py --split tune
    PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json

It prints the station it picked for each town and how far away it is. Check those before trusting the scores.
"""

from __future__ import annotations

import argparse
import urllib.error
import urllib.request
from pathlib import Path

from backtest import gsod
from backtest.runner import LOCATIONS, SPLITS
from backtest.truth import parse_gsod_csv


def get_text(url: str) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": "paala-frost/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", choices=sorted(SPLITS), default="tune")
    ap.add_argument("--out", type=Path, default=Path("data/stations"))
    ap.add_argument("--max-km", type=float, default=40.0)
    args = ap.parse_args()

    seasons = SPLITS[args.split]
    start, end = seasons[0][0], seasons[-1][1]
    years = range(start.year, end.year + 2)  # +1 for the morning after the last night

    history = get_text(gsod.ISD_HISTORY_URL)
    if history is None:
        print("could not download the NOAA station list")
        return 1
    stations = gsod.parse_isd_history(history)
    args.out.mkdir(parents=True, exist_ok=True)

    for loc in LOCATIONS:
        found = gsod.nearest_station(stations, loc.lat, loc.lon, start, end, args.max_km)
        if found is None:
            print(f"{loc.name}: no GSOD station within {args.max_km:.0f} km; this town stays on ERA5")
            continue
        st, km = found
        texts = [t for y in years if (t := get_text(gsod.gsod_url(st.id, y)))]
        joined = gsod.join_csvs(texts)
        days = parse_gsod_csv(joined) if joined else {}
        if not days:
            print(f"{loc.name}: {st.name} ({st.id}, {km:.0f} km) has no daily minima for these years; skipped")
            continue
        (args.out / f"{loc.key}.csv").write_text(joined)
        print(f"{loc.name}: {st.name} ({st.id}), {km:.0f} km away, {len(days)} days")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

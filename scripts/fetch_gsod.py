"""Download NOAA GSOD station minima for the backtest towns into data/stations/<key>.csv.

Run on a laptop (NOAA is not reachable from the cloud session), then score against stations instead of ERA5:

    PYTHONPATH=src python scripts/fetch_gsod.py
    PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json

By default one file per town covers every split (tune and test), so fetching for one split never leaves another
without data. For each town it tries the stations within --max-km, nearest first, and keeps the one whose
downloaded days cover the most nights. It prints the station, its distance and its coverage of each split. Check
those before trusting the scores. The runner falls back to ERA5 for any split a town's file covers too thinly.
"""

from __future__ import annotations

import argparse
import urllib.error
import urllib.request
from pathlib import Path

from backtest import gsod
from backtest.runner import LOCATIONS, SPLITS, nights_between
from backtest.truth import MIN_STATION_COVERAGE, parse_gsod_csv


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
    ap.add_argument("--split", choices=["all", *sorted(SPLITS)], default="all")
    ap.add_argument("--out", type=Path, default=Path("data/stations"))
    ap.add_argument("--max-km", type=float, default=40.0)
    args = ap.parse_args()

    names = sorted(SPLITS) if args.split == "all" else [args.split]
    night_sets = [[d for s, e in SPLITS[n] for d in nights_between(s, e)] for n in names]
    start = min(ns[0] for ns in night_sets)
    end = max(ns[-1] for ns in night_sets)
    years = range(start.year, end.year + 2)  # +1 for the morning after the last night

    history = get_text(gsod.ISD_HISTORY_URL)
    if history is None:
        print("could not download the NOAA station list")
        return 1
    stations = gsod.parse_isd_history(history)
    args.out.mkdir(parents=True, exist_ok=True)

    texts: dict[str, str] = {}

    def days_for(st: gsod.Station) -> dict:
        texts[st.id] = gsod.join_csvs([t for y in years if (t := get_text(gsod.gsod_url(st.id, y)))])
        return parse_gsod_csv(texts[st.id]) if texts[st.id] else {}

    for loc in LOCATIONS:
        cands = gsod.candidates(stations, loc.lat, loc.lon, start, args.max_km)
        if not cands:
            print(f"{loc.name}: no GSOD station within {args.max_km:.0f} km; this town stays on ERA5")
            continue
        found = gsod.pick_station(cands, days_for, night_sets, MIN_STATION_COVERAGE)
        if found is None:
            tried = ", ".join(f"{s.id} ({km:.0f} km)" for s, km in cands)
            print(f"{loc.name}: stations within {args.max_km:.0f} km have too few daily minima ({tried}); ERA5")
            continue
        st, km, days, covs = found
        (args.out / f"{loc.key}.csv").write_text(texts[st.id])
        cov = ", ".join(f"{n} {c:.0%}" for n, c in zip(names, covs, strict=True))
        print(f"{loc.name}: {st.name} ({st.id}), {km:.0f} km away, {len(days)} days; nights covered: {cov}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

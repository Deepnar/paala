"""Run tonight's pipeline locally against made-up farms in the backtest towns, printing what would be sent.

Uses the live Open-Meteo forecast (needs internet) and an in-memory store: no Telegram, no AWS, nothing sent.

    PYTHONPATH=src python scripts/dry_run_night.py
    PYTHONPATH=src python scripts/dry_run_night.py --date 2026-12-18 --lang en --map-out web/public/tonight.json
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, date, datetime
from pathlib import Path

from backtest.runner import LOCATIONS
from common.farm_risk import current_night
from common.grid import cell_id
from common.store import Farm, MemoryStore, farm_id_for
from handlers.nightly import run_night
from handlers.summarise import tonight_map


def demo_store(lang: str, crop: str, sow: int) -> MemoryStore:
    store = MemoryStore()
    now = datetime.now(UTC)
    for i, loc in enumerate(LOCATIONS, start=1):
        store.put_farm(
            Farm(
                farm_id=farm_id_for(i),
                chat_id=i,
                lang=lang,
                step="done",
                lat=loc.lat,
                lon=loc.lon,
                cell_id=cell_id(loc.lat, loc.lon),
                crop=crop,
                sow_month=sow,
                power_window="evening",
                consent_at=now,
                active=True,
            )
        )
    return store


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", type=date.fromisoformat, help="night to score (default: tonight in IST)")
    ap.add_argument("--lang", choices=("hi", "en"), default="hi")
    ap.add_argument("--crop", default="mustard")
    ap.add_argument("--sow", type=int, default=10)
    ap.add_argument("--map-out", type=Path, help="also write tonight's per-cell map data here")
    args = ap.parse_args()

    now = datetime.now(UTC)
    night = args.date or current_night(now)
    store = demo_store(args.lang, args.crop, args.sow)
    names = {farm_id_for(i): loc.name for i, loc in enumerate(LOCATIONS, start=1)}
    run = run_night(store, night, now)

    print(json.dumps(run.report, indent=1))
    for r in run.results:
        print(f"\n{names[r.farm_id]}: {r.decision.kind or 'silent'} ({r.decision.reason}, level {r.level})")
        for o in r.outgoing:
            print("  " + str(o.payload.get("text")))
    if args.map_out:
        note = "Live forecast for the backtest towns, scored for mustard."
        doc = tonight_map(store.cells.values(), night, args.crop, note=note)
        doc["towns"] = [
            {"name": loc.name, "lat": loc.lat, "lon": loc.lon, "cell_id": cell_id(loc.lat, loc.lon)}
            for loc in LOCATIONS
        ]
        args.map_out.parent.mkdir(parents=True, exist_ok=True)
        args.map_out.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
        print(f"\nwrote {args.map_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

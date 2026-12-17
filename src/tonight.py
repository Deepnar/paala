"""Score tonight (or any recent night) for one place from the command line. Needs internet.

    python -m tonight --lat 29.91 --lon 73.88 --crop mustard --sow 10
    python -m tonight --lat 29.91 --lon 73.88 --crop mustard --sow 10 --date 2026-12-15 --lang en

Uses the same 00 UTC run, rules and messages as the nightly pipeline.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import UTC, date, datetime

from common import config, openmeteo
from common.alerts import Kind, decide
from common.crops import get_crop, is_sensitive
from common.grid import cell_center, cell_id
from common.messages import LANGS, frost_alert, not_sure
from common.openmeteo import Point
from common.risk import assess, model_features


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--crop", default="mustard")
    ap.add_argument("--sow", type=int, default=10, help="sowing month, 1-12")
    ap.add_argument("--date", type=date.fromisoformat, default=date.today())
    ap.add_argument("--lang", choices=LANGS, default="hi")
    args = ap.parse_args(argv)

    cid = cell_id(args.lat, args.lon)
    lat, lon = cell_center(cid)
    crop = get_crop(args.crop)
    cell = openmeteo.fetch_live([Point(lat, lon)], args.date)[0]
    feats = {m: f for m, s in cell.series.items() if (f := model_features(m, s, args.date)) is not None}
    run_age = (datetime.now(UTC).replace(tzinfo=None) - cell.run_time).total_seconds() / 3600 if cell.run_time else None
    a = assess(feats, crit_c=crop.crit_c, run_age_h=run_age if args.date == date.today() else None)
    sensitive = is_sensitive(crop.key, args.sow, args.date.month)

    print(f"cell {cid}  night {args.date}  run {cell.run_time}  models {sorted(feats)}")
    missing = [m for m in config.MODELS if m not in cell.series]
    if missing:
        print(f"WARNING: no temperature from {', '.join(missing)}; check the model names", file=sys.stderr)
    for m, f in sorted(feats.items()):
        print(f"  {m:16s} Tmin {f.tmin:5.1f} °C at {f.tmin_time:%H:%M}  cloud {f.cloud:5.1f} %  wind {f.wind:4.1f} m/s")
    sev = f"{a.severity:.1f}" if a.severity is not None else "n/a"
    print(f"level {a.level.name}  {a.agreement_text} agree  ground est. median {sev} °C  not_sure {a.not_sure_reasons}")
    d = decide(a, sensitive=sensitive, active=True, night_date=args.date)
    print(f"decision: {d.kind or 'silent'} ({d.reason})")
    if d.kind is Kind.ALERT:
        print(frost_alert(a, crop, args.lang).text)
    elif d.kind is Kind.NOT_SURE:
        print(not_sure(args.lang).text)
    print(openmeteo.ATTRIBUTION, file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())

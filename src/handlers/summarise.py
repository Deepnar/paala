"""Step 4 of the nightly run: a short run report, and tonight's map data for the dashboard."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import date, datetime

from common import openmeteo
from common.crops import get_crop
from common.grid import cell_center
from common.risk import assess
from common.store import CellNight


def run_report(night_date: date, fetched: Sequence[dict], notified: Sequence[dict], now: datetime) -> dict:
    """What happened tonight, for logs and a CloudWatch metric. `notified` holds `NotifyResult.summary()` dicts,
    plus "sent": False where a send failed. Holds no farm ids or chat ids."""
    kinds = Counter(r["kind"] for r in notified)
    reasons = Counter(r["reason"] for r in notified if r["kind"] == "silent")
    return {
        "night": night_date.isoformat(),
        "finished_at": now.isoformat(timespec="seconds"),
        "cells": len(fetched),
        "cells_failed": sum(1 for f in fetched if not f.get("ok")),
        "errors": dict(sorted(Counter(f["error"] for f in fetched if f.get("error")).items())),
        "farms": len(notified),
        "alerts": kinds.get("alert", 0),
        "not_sure": kinds.get("not_sure", 0),
        "silent": kinds.get("silent", 0),
        "silent_reasons": dict(sorted(reasons.items())),
        "send_failed": sum(1 for r in notified if r.get("sent") is False),
    }


def tonight_map(cells: Iterable[CellNight], night_date: date, crop_key: str = "mustard", note: str = "") -> dict:
    """Tonight's risk per forecast cell for the public map. Cells only: no farm, count or chat is included."""
    crit = get_crop(crop_key).crit_c
    out = []
    for cn in sorted(cells, key=lambda c: c.cell_id):
        lat, lon = cell_center(cn.cell_id)
        a = assess(cn.models, crit_c=crit)
        out.append(
            {
                "cell_id": cn.cell_id,
                "lat": lat,
                "lon": lon,
                "level": a.level.name.lower(),
                "not_sure": a.not_sure,
                "agreeing": a.agreeing,
                "n_models": a.n_models,
                "tmin_c": round(a.tmin_median, 1) if a.tmin_median is not None else None,
                "ground_c": round(a.severity, 1) if a.severity is not None else None,
                "clear_calm": a.clear_calm,
                "coldest_time": a.coldest_time.isoformat(timespec="minutes") if a.coldest_time else None,
            }
        )
    return {
        "meta": {
            "night": night_date.isoformat(),
            "crop": crop_key,
            "crit_c": crit,
            "grid_deg": 0.25,
            "note": note,
            "attribution": openmeteo.ATTRIBUTION,
        },
        "cells": out,
    }

"""Step 2 of the nightly run: fetch tonight's forecast for each cell and store its per-model features.

Scores are worked out per farm in `notify`, because the threshold depends on the crop; the cell's model features
are what every farm in the cell shares.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from common import config, openmeteo
from common.grid import cell_center
from common.openmeteo import GetJson, Point
from common.risk import model_features
from common.store import CellNight, Store

BATCH = 50  # cells per Open-Meteo request


def fetch_score(
    cell_ids: Sequence[str],
    night_date: date,
    store: Store,
    now: datetime,
    get_json: GetJson = openmeteo.http_get_json,
) -> list[dict]:
    """Fetch the 00 UTC run for every cell, keep each model that has the night, write one CellNight per cell."""
    out: list[dict] = []
    for i in range(0, len(cell_ids), BATCH):
        batch = list(cell_ids[i : i + BATCH])
        points = [Point(*cell_center(c)) for c in batch]
        try:
            forecasts = openmeteo.fetch_live(points, night_date, config.MODELS, get_json=get_json)
        except Exception as exc:  # one failed batch must not stop the others; the summary reports it
            out.extend({"cell_id": c, "ok": False, "error": type(exc).__name__} for c in batch)
            continue
        for cid, fc in zip(batch, forecasts, strict=True):
            feats = {m: f for m, s in fc.series.items() if (f := model_features(m, s, night_date)) is not None}
            store.put_cell_night(CellNight(cid, night_date, fc.run_time, feats, now))
            out.append({"cell_id": cid, "ok": bool(feats), "models": sorted(feats)})
    return out

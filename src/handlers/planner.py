"""Step 1 of the nightly run: which forecast cells have active farms tonight."""

from __future__ import annotations

from common.grid import cell_center
from common.store import Store, cells_of


def plan(store: Store) -> list[dict]:
    """One entry per cell with at least one active, signed-up farm. Farms in a cell share one forecast."""
    out = []
    for cid in cells_of(store.active_farms()):
        lat, lon = cell_center(cid)
        out.append({"cell_id": cid, "lat": lat, "lon": lon})
    return out

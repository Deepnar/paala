"""Forecast grid cells. Farms in the same ~25 km cell share one forecast fetch and one score."""

from __future__ import annotations

from common import config


def snap(value: float, step: float = config.GRID_DEG) -> float:
    """Round to the nearest grid line (0.25° by default)."""
    return round(round(value / step) * step, 4)


def cell_id(lat: float, lon: float) -> str:
    """Stable id such as '29.25_75.75' for the cell a point belongs to."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"coordinates out of range: {lat}, {lon}")
    return f"{snap(lat):.2f}_{snap(lon):.2f}"


def cell_center(cid: str) -> tuple[float, float]:
    lat, lon = cid.split("_")
    return float(lat), float(lon)


def map_cells() -> list[str]:
    """The fixed cells of the public map (config.MAP_*), south-west to north-east."""
    step = config.MAP_STEP_DEG
    n_lat = round((config.MAP_LAT[1] - config.MAP_LAT[0]) / step)
    n_lon = round((config.MAP_LON[1] - config.MAP_LON[0]) / step)
    return [
        cell_id(config.MAP_LAT[0] + i * step, config.MAP_LON[0] + j * step)
        for i in range(n_lat + 1)
        for j in range(n_lon + 1)
    ]

"""Fake Open-Meteo answers and a signed-up farm, shared by the bot and nightly-run tests."""

from datetime import UTC, date, datetime, timedelta

from common import config
from common.store import Farm, farm_id_for

NIGHT = date(2026, 1, 10)
NOW = datetime(2026, 1, 10, 11, 0, tzinfo=UTC)  # 16:30 IST


def single_run_doc(lat: float, lon: float, low: float, cloud: float = 5.0, wind: float = 1.0) -> dict:
    """72 hourly values from local midnight on NIGHT; the coldest hour is 06:00 the next morning at `low` °C."""
    t0 = datetime.combine(NIGHT, datetime.min.time())
    times = [t0 + timedelta(hours=h) for h in range(72)]
    dawn = t0 + timedelta(hours=30)
    temps = [round(low + abs((t - dawn).total_seconds()) / 3600 * 0.5, 2) for t in times]
    hourly: dict[str, list] = {"time": [t.isoformat(timespec="minutes") for t in times]}
    for i, m in enumerate(config.MODELS):
        hourly[f"temperature_2m_{m}"] = [x + 0.2 * i for x in temps]
        hourly[f"dew_point_2m_{m}"] = [x - 3 for x in temps]
        hourly[f"cloud_cover_{m}"] = [cloud] * len(times)
        hourly[f"wind_speed_10m_{m}"] = [wind] * len(times)
        hourly[f"precipitation_{m}"] = [0.0] * len(times)
    return {"latitude": lat, "longitude": lon, "elevation": 200.0, "hourly": hourly}


def fake_get_json(lows: dict[tuple[float, float], float]):
    """get_json that answers single-run requests with one doc per requested point."""
    from urllib.parse import parse_qs, urlparse

    def get(url: str):
        q = parse_qs(urlparse(url).query)
        lats = [float(x) for x in q["latitude"][0].split(",")]
        lons = [float(x) for x in q["longitude"][0].split(",")]
        docs = [single_run_doc(la, lo, lows.get((la, lo), 9.0)) for la, lo in zip(lats, lons, strict=True)]
        return docs[0] if len(docs) == 1 else docs

    return get


def signed_up_farm(chat_id: int = 101, lat: float = 29.15, lon: float = 75.72, crop: str = "mustard") -> Farm:
    from common.grid import cell_id

    return Farm(
        farm_id=farm_id_for(chat_id),
        chat_id=chat_id,
        lang="hi",
        step="done",
        lat=lat,
        lon=lon,
        cell_id=cell_id(lat, lon),
        crop=crop,
        sow_month=10,  # mustard sown in October is sensitive in Dec-Jan
        power_window="evening",
        consent_at=NOW,
        active=True,
    )

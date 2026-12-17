"""Crop table: which months a crop is frost-sensitive, and its critical ground temperature.

Starting values come from PAALA_PLAN.md §4 and must be checked by someone with farm knowledge before the demo.
The sensitive stage is derived from the sowing month the farmer gives at sign-up.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Crop:
    key: str
    name_en: str
    name_hi: str
    crit_c: float  # alert when the estimated ground temperature is at or below this
    sensitive_after_sowing: tuple[int, int] | None  # inclusive month offsets from sowing; None = always sensitive
    stage_en: str
    stage_hi: str
    name_pa: str = ""  # Gurmukhi, for Punjab farmers; voice stays Hindi (no Punjabi Polly voice)
    stage_pa: str = ""


CROPS: dict[str, Crop] = {
    c.key: c
    for c in (
        # Mustard sown in Oct flowers and fills pods in Dec-Jan.
        Crop("mustard", "Mustard", "सरसों", 0.0, (2, 3), "flowering / pod fill", "फूल और फली", "ਸਰ੍ਹੋਂ", "ਫੁੱਲ ਅਤੇ ਫਲੀ"),
        # Potato canopy is exposed from emergence (about a month after planting) until harvest.
        Crop("potato", "Potato", "आलू", 0.0, (1, 3), "leaf canopy", "पत्तियाँ", "ਆਲੂ", "ਪੱਤੇ"),
        # Gram (chickpea) sown in Oct flowers in Jan-Feb.
        Crop("gram", "Gram (chickpea)", "चना", 0.0, (3, 4), "flowering", "फूल", "ਛੋਲੇ", "ਫੁੱਲ"),
        # Wheat at tillering (Dec-Jan for Nov sowing) is fairly tolerant.
        Crop("wheat", "Wheat", "गेहूँ", -2.0, (1, 2), "tillering", "कल्ले", "ਕਣਕ", "ਬੂਝਾ ਮਾਰਨ"),
        # Tomato, peas and other vegetables are sensitive at every stage.
        Crop(
            "vegetables",
            "Vegetables (tomato, peas)",
            "सब्ज़ियाँ (टमाटर, मटर)",
            1.0,
            None,
            "all stages",
            "हर अवस्था",
            "ਸਬਜ਼ੀਆਂ (ਟਮਾਟਰ, ਮਟਰ)",
            "ਹਰ ਪੜਾਅ",
        ),
    )
}


def get_crop(key: str) -> Crop:
    try:
        return CROPS[key]
    except KeyError as exc:
        raise ValueError(f"unknown crop: {key!r}") from exc


def months_since_sowing(sow_month: int, month: int) -> int:
    """Whole months from the sowing month to `month`, wrapping over the new year (Oct -> Jan = 3)."""
    for m in (sow_month, month):
        if not 1 <= m <= 12:
            raise ValueError(f"month out of range: {m}")
    return (month - sow_month) % 12


def is_sensitive(crop_key: str, sow_month: int, month: int) -> bool:
    """True when the crop is in a frost-sensitive stage in `month`."""
    crop = get_crop(crop_key)
    if crop.sensitive_after_sowing is None:
        return True
    start, end = crop.sensitive_after_sowing
    return start <= months_since_sowing(sow_month, month) <= end

"""The /why reply: tonight's score worked through from the stored numbers, one line per weather model.

PAALA_PLAN.md §1 lists /why as a Bedrock explanation "constrained to the computed numbers". This version is a fixed
template filled only with those numbers, so it can't say anything the rules didn't compute, costs nothing and works
before AWS is set up. A Bedrock rewording can sit on top later.
"""

from __future__ import annotations

from collections.abc import Mapping

from common.crops import Crop
from common.messages import deg_text, hour_en, hour_hi
from common.risk import DEFAULT_RULES, Assessment, Level, ModelFeatures, Rules, ground_estimate, radiative_factor

MODEL_NAMES = {
    "ecmwf_ifs025": ("ECMWF (यूरोप)", "ECMWF (Europe)"),
    "gfs_seamless": ("GFS (अमेरिका)", "GFS (USA)"),
    "icon_seamless": ("ICON (जर्मनी)", "ICON (Germany)"),
}

SKY_HI = {1.0: "साफ़ और शांत", 0.5: "थोड़ा साफ़", 0.0: "बादल या हवा"}
SKY_EN = {1.0: "clear and calm", 0.5: "partly clear", 0.0: "cloudy or windy"}


def _hour(f: ModelFeatures, hi: bool) -> str:
    return hour_hi(f.tmin_time) if hi else hour_en(f.tmin_time)


def why_text(
    a: Assessment,
    models: Mapping[str, ModelFeatures],
    crop: Crop,
    lang: str = "hi",
    farm_offset: float = 0.0,
    rules: Rules = DEFAULT_RULES,
) -> str:
    """Plain explanation of `a`, built from the same features and rules that produced it."""
    hi = lang == "hi"
    if not models:
        return "आज रात का अनुमान अभी तैयार नहीं है।" if hi else "Tonight's forecast isn't ready yet."
    lines = []
    if hi:
        lines.append(
            f"आज रात का हिसाब ({crop.name_hi}, {crop.stage_hi}): पाला तब माना जाता है जब फसल के पास का तापमान "
            f"{deg_text(crop.crit_c)} या उससे कम हो।"
        )
    else:
        lines.append(
            f"How tonight was scored ({crop.name_en.lower()}, {crop.stage_en}): frost counts when the temperature "
            f"at the crop is {deg_text(crop.crit_c)} or lower."
        )
    for key in sorted(models):
        f = models[key]
        name = MODEL_NAMES.get(key, (key, key))[0 if hi else 1]
        g = ground_estimate(f, farm_offset, rules)
        sky = (SKY_HI if hi else SKY_EN)[radiative_factor(f.cloud, f.wind, rules)]
        frost = g <= a.crit_c
        if hi:
            mark = "पाला" if frost else "पाला नहीं"
            lines.append(
                f"• {name}: सबसे कम {deg_text(rules.tmin(f))} ({_hour(f, hi)}), बादल {round(f.cloud)}%, "
                f"हवा {f.wind:.1f} मी/से, {sky} → फसल के पास लगभग {deg_text(g)}: {mark}"
            )
        else:
            mark = "frost" if frost else "no frost"
            lines.append(
                f"• {name}: low {deg_text(rules.tmin(f))} ({_hour(f, hi)}), cloud {round(f.cloud)}%, "
                f"wind {f.wind:.1f} m/s, {sky} → about {deg_text(g)} at the crop: {mark}"
            )
    off = round(rules.offset_clear_c)
    if hi:
        lines.append(
            f"साफ़ आसमान और शांत हवा में फसल के पास का तापमान हवा से लगभग {off} डिग्री कम माना जाता है। "
            "हर मॉडल का तापमान उसकी पिछली सर्दियों की गर्म गलती घटाकर लिया गया है।"
        )
    else:
        lines.append(
            f"On a clear, calm night the crop is taken to be about {off} °C colder than the air. Each model's low "
            "has its warm error from past winters taken off."
        )
    lines.append(_verdict(a, hi))
    lines.append("यह IMD की आधिकारिक चेतावनी नहीं है।" if hi else "This is not an official IMD warning.")
    return "\n".join(lines)


def _verdict(a: Assessment, hi: bool) -> str:
    if a.not_sure:
        if "models_disagree" in a.not_sure_reasons:
            return (
                "नतीजा: पक्का नहीं, क्योंकि मॉडल अलग-अलग बात कह रहे हैं।" if hi else "Result: not sure, the models disagree."
            )
        return (
            "नतीजा: पक्का नहीं, अनुमान अधूरा या पुराना है।" if hi else "Result: not sure, the forecast is incomplete or old."
        )
    word = {Level.HIGH: ("ज़्यादा खतरा", "high risk"), Level.MEDIUM: ("मध्यम खतरा", "moderate risk")}
    if a.level in word:
        w = word[a.level][0 if hi else 1]
        return (
            f"नतीजा: {a.n_models} में से {a.agreeing} मॉडल पाला दिखाते हैं, इसलिए {w}।"
            if hi
            else (f"Result: {a.agreeing} of {a.n_models} models show frost, so {w}.")
        )
    return "नतीजा: कोई खास खतरा नहीं।" if hi else "Result: no real risk."

"""The /why reply: tonight's score worked through from the stored numbers, one line per weather model.

PAALA_PLAN.md §1 lists /why as a Bedrock explanation "constrained to the computed numbers". This version is a fixed
template filled only with those numbers, so it can't say anything the rules didn't compute, costs nothing and works
before AWS is set up. A Bedrock rewording can sit on top later.
"""

from __future__ import annotations

from collections.abc import Mapping

from common.crops import Crop
from common.messages import deg_text, hour_en, hour_hi, hour_pa
from common.risk import DEFAULT_RULES, Assessment, Level, ModelFeatures, Rules, ground_estimate, radiative_factor

# lang -> model key -> display name
MODEL_NAMES = {
    "hi": {"ecmwf_ifs025": "ECMWF (यूरोप)", "gfs_seamless": "GFS (अमेरिका)", "icon_seamless": "ICON (जर्मनी)"},
    "pa": {"ecmwf_ifs025": "ECMWF (ਯੂਰਪ)", "gfs_seamless": "GFS (ਅਮਰੀਕਾ)", "icon_seamless": "ICON (ਜਰਮਨੀ)"},
    "en": {"ecmwf_ifs025": "ECMWF (Europe)", "gfs_seamless": "GFS (USA)", "icon_seamless": "ICON (Germany)"},
}
HOURS = {"hi": hour_hi, "pa": hour_pa, "en": hour_en}

W = {
    "hi": {
        "pending": "आज रात का अनुमान अभी तैयार नहीं है।",
        "head": "आज रात का हिसाब ({crop}, {stage}): पाला तब माना जाता है जब फसल के पास का तापमान {crit} या उससे कम हो।",
        "line": "• {name}: सबसे कम {low} ({when}), बादल {cloud}%, हवा {wind} मी/से, {sky} → फसल के पास लगभग {g}: {mark}",
        "sky": {1.0: "साफ़ और शांत", 0.5: "थोड़ा साफ़", 0.0: "बादल या हवा"},
        "frost": "पाला",
        "no_frost": "पाला नहीं",
        "how": (
            "साफ़ आसमान और शांत हवा में फसल के पास का तापमान हवा से लगभग {off} डिग्री कम माना जाता है। "
            "हर मॉडल का तापमान उसकी पिछली सर्दियों की गर्म गलती घटाकर लिया गया है।"
        ),
        "disagree": "नतीजा: पक्का नहीं, क्योंकि मॉडल अलग-अलग बात कह रहे हैं।",
        "incomplete": "नतीजा: पक्का नहीं, अनुमान अधूरा या पुराना है।",
        "risk": "नतीजा: {n} में से {k} मॉडल पाला दिखाते हैं, इसलिए {w}।",
        "high": "ज़्यादा खतरा",
        "medium": "मध्यम खतरा",
        "none": "नतीजा: कोई खास खतरा नहीं।",
        "foot": "यह IMD की आधिकारिक चेतावनी नहीं है।",
    },
    "pa": {
        "pending": "ਅੱਜ ਰਾਤ ਦਾ ਅਨੁਮਾਨ ਅਜੇ ਤਿਆਰ ਨਹੀਂ।",
        "head": "ਅੱਜ ਰਾਤ ਦਾ ਹਿਸਾਬ ({crop}, {stage}): ਕੋਰਾ ਤਦ ਮੰਨਿਆ ਜਾਂਦਾ ਹੈ ਜਦੋਂ ਫ਼ਸਲ ਕੋਲ ਤਾਪਮਾਨ {crit} ਜਾਂ ਇਸ ਤੋਂ ਘੱਟ ਹੋਵੇ।",
        "line": "• {name}: ਸਭ ਤੋਂ ਘੱਟ {low} ({when}), ਬੱਦਲ {cloud}%, ਹਵਾ {wind} ਮੀ/ਸ, {sky} → ਫ਼ਸਲ ਕੋਲ ਲਗਭਗ {g}: {mark}",
        "sky": {1.0: "ਸਾਫ਼ ਅਤੇ ਸ਼ਾਂਤ", 0.5: "ਥੋੜ੍ਹਾ ਸਾਫ਼", 0.0: "ਬੱਦਲ ਜਾਂ ਹਵਾ"},
        "frost": "ਕੋਰਾ",
        "no_frost": "ਕੋਰਾ ਨਹੀਂ",
        "how": (
            "ਸਾਫ਼ ਅਸਮਾਨ ਅਤੇ ਸ਼ਾਂਤ ਹਵਾ ਵਿੱਚ ਫ਼ਸਲ ਕੋਲ ਤਾਪਮਾਨ ਹਵਾ ਨਾਲੋਂ ਲਗਭਗ {off} ਡਿਗਰੀ ਘੱਟ ਮੰਨਿਆ ਜਾਂਦਾ ਹੈ। "
            "ਹਰ ਮਾਡਲ ਦਾ ਤਾਪਮਾਨ ਉਸ ਦੀ ਪਿਛਲੀਆਂ ਸਰਦੀਆਂ ਦੀ ਗਰਮ ਗਲਤੀ ਘਟਾ ਕੇ ਲਿਆ ਗਿਆ ਹੈ।"
        ),
        "disagree": "ਨਤੀਜਾ: ਪੱਕਾ ਨਹੀਂ, ਕਿਉਂਕਿ ਮਾਡਲ ਵੱਖ-ਵੱਖ ਗੱਲ ਕਹਿ ਰਹੇ ਹਨ।",
        "incomplete": "ਨਤੀਜਾ: ਪੱਕਾ ਨਹੀਂ, ਅਨੁਮਾਨ ਅਧੂਰਾ ਜਾਂ ਪੁਰਾਣਾ ਹੈ।",
        "risk": "ਨਤੀਜਾ: {n} ਵਿੱਚੋਂ {k} ਮਾਡਲ ਕੋਰਾ ਦਿਖਾਉਂਦੇ ਹਨ, ਇਸ ਲਈ {w}।",
        "high": "ਜ਼ਿਆਦਾ ਖ਼ਤਰਾ",
        "medium": "ਦਰਮਿਆਨਾ ਖ਼ਤਰਾ",
        "none": "ਨਤੀਜਾ: ਕੋਈ ਖ਼ਾਸ ਖ਼ਤਰਾ ਨਹੀਂ।",
        "foot": "ਇਹ IMD ਦੀ ਸਰਕਾਰੀ ਚੇਤਾਵਨੀ ਨਹੀਂ ਹੈ।",
    },
    "en": {
        "pending": "Tonight's forecast isn't ready yet.",
        "head": (
            "How tonight was scored ({crop}, {stage}): frost counts when the temperature at the crop is {crit} "
            "or lower."
        ),
        "line": "• {name}: low {low} ({when}), cloud {cloud}%, wind {wind} m/s, {sky} → about {g} at the crop: {mark}",
        "sky": {1.0: "clear and calm", 0.5: "partly clear", 0.0: "cloudy or windy"},
        "frost": "frost",
        "no_frost": "no frost",
        "how": (
            "On a clear, calm night the crop is taken to be about {off} °C colder than the air. Each model's low has "
            "its warm error from past winters taken off."
        ),
        "disagree": "Result: not sure, the models disagree.",
        "incomplete": "Result: not sure, the forecast is incomplete or old.",
        "risk": "Result: {k} of {n} models show frost, so {w}.",
        "high": "high risk",
        "medium": "moderate risk",
        "none": "Result: no real risk.",
        "foot": "This is not an official IMD warning.",
    },
}


def _crop(crop: Crop, lang: str) -> tuple[str, str]:
    if lang == "hi":
        return crop.name_hi, crop.stage_hi
    if lang == "pa":
        return crop.name_pa or crop.name_hi, crop.stage_pa or crop.stage_hi
    return crop.name_en.lower(), crop.stage_en


def why_text(
    a: Assessment,
    models: Mapping[str, ModelFeatures],
    crop: Crop,
    lang: str = "hi",
    farm_offset: float = 0.0,
    rules: Rules = DEFAULT_RULES,
) -> str:
    """Plain explanation of `a`, built from the same features and rules that produced it."""
    lang = lang if lang in W else "hi"
    w = W[lang]
    if not models:
        return w["pending"]
    name, stage = _crop(crop, lang)
    lines = [w["head"].format(crop=name, stage=stage, crit=deg_text(crop.crit_c))]
    for key in sorted(models):
        f = models[key]
        g = ground_estimate(f, farm_offset, rules)
        lines.append(
            w["line"].format(
                name=MODEL_NAMES[lang].get(key, key),
                low=deg_text(rules.tmin(f)),
                when=HOURS[lang](f.tmin_time),
                cloud=round(f.cloud),
                wind=f"{f.wind:.1f}",
                sky=w["sky"][radiative_factor(f.cloud, f.wind, rules)],
                g=deg_text(g),
                mark=w["frost"] if g <= a.crit_c else w["no_frost"],
            )
        )
    lines.append(w["how"].format(off=round(rules.offset_clear_c)))
    lines.append(_verdict(a, w))
    lines.append(w["foot"])
    return "\n".join(lines)


def _verdict(a: Assessment, w: dict) -> str:
    if a.not_sure:
        return w["disagree"] if "models_disagree" in a.not_sure_reasons else w["incomplete"]
    if a.level is Level.HIGH:
        return w["risk"].format(n=a.n_models, k=a.agreeing, w=w["high"])
    if a.level is Level.MEDIUM:
        return w["risk"].format(n=a.n_models, k=a.agreeing, w=w["medium"])
    return w["none"]

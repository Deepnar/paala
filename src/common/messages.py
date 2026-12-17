"""Alert wording. Hand-written templates, not machine translation (PAALA_PLAN.md §1d, §7).

Each message has `text` (shown in chat) and `speech` (sent to text-to-speech: no symbols, spoken numbers). The Hindi
must be read by a native speaker before the demo. Advice quotes IMD's published action (light evening irrigation);
no doses are given. Every message says it is not an official IMD warning.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from common import config
from common.crops import Crop
from common.risk import Assessment, Level

LANGS = ("hi", "pa", "en")  # Punjabi is text only: its voice note is the Hindi speech (Polly has no Punjabi)


@dataclass(frozen=True)
class Message:
    lang: str
    text: str
    speech: str


def hour_hi(t: datetime) -> str:
    h = t.hour
    part = "सुबह" if 4 <= h < 12 else "शाम" if 16 <= h < 19 else "रात"
    h12 = h % 12 or 12
    return f"{part} {h12} बजे"


def hour_pa(t: datetime) -> str:
    h = t.hour
    part = "ਸਵੇਰੇ" if 4 <= h < 12 else "ਸ਼ਾਮ" if 16 <= h < 19 else "ਰਾਤ"
    return f"{part} {h % 12 or 12} ਵਜੇ"


def hour_en(t: datetime) -> str:
    h12 = t.hour % 12 or 12
    return f"{h12} {'AM' if t.hour < 12 else 'PM'}"


def deg_text(v: float) -> str:
    return f"{round(v):d}°C"


def _deg_speech_hi(v: float) -> str:
    r = round(v)
    return f"माइनस {abs(r)} डिग्री" if r < 0 else f"{r} डिग्री"


def _deg_speech_en(v: float) -> str:
    r = round(v)
    unit = "degree" if abs(r) == 1 else "degrees"
    return f"minus {abs(r)} {unit}" if r < 0 else f"{r} {unit}"


def _rain_expected(a: Assessment) -> bool:
    return a.rain_24h is not None and a.rain_24h >= config.RAIN_SKIP_IRRIGATION_MM


def _crop_low(a: Assessment) -> float | None:
    """The estimated low at crop height, when it rounds to a different whole degree than the air low.

    The air low is what a thermometer or a weather app shows; the crop-level estimate is what frost damage follows.
    Both go in the message so the farmer sees the number the warning is really about.
    """
    if a.severity is None or a.tmin_median is None or round(a.severity) >= round(a.tmin_median):
        return None
    return a.severity


def _cold_night(a: Assessment) -> bool:
    return a.tmin_median is not None and a.tmin_median <= config.COLD_NIGHT_TMIN_C


COLD_LINE = {
    "hi": " रात बहुत ठंडी रहेगी: पशुओं को ढके हुए बाड़े में रखें और घर के बुज़ुर्गों और बच्चों को गर्म रखें।",
    "pa": " ਰਾਤ ਬਹੁਤ ਠੰਢੀ ਰਹੇਗੀ: ਪਸ਼ੂਆਂ ਨੂੰ ਢੱਕੀ ਥਾਂ ਵਿੱਚ ਰੱਖੋ ਅਤੇ ਘਰ ਦੇ ਬਜ਼ੁਰਗਾਂ ਤੇ ਬੱਚਿਆਂ ਨੂੰ ਨਿੱਘਾ ਰੱਖੋ।",
    "en": " It will be a very cold night: keep animals in a covered shed and keep elderly people and children warm.",
}


def frost_alert(a: Assessment, crop: Crop, lang: str = "hi", record: tuple[int, int] | None = None) -> Message:
    """The alert. `record` is (warnings followed by frost, warnings answered) from track_record.area_record."""
    if a.level is Level.NONE or a.tmin_median is None or a.coldest_time is None:
        raise ValueError("frost_alert needs a MEDIUM or HIGH assessment with a forecast")
    if lang == "hi":
        level = "ज़्यादा" if a.level is Level.HIGH else "मध्यम"
        sky = " आसमान साफ़ और हवा शांत रहेगी।" if a.clear_calm else ""
        advice = (
            "बारिश की संभावना है, इसलिए अलग से पानी न लगाएँ।"
            if _rain_expected(a)
            else "IMD की सलाह: आज शाम खेत में हल्का पानी लगाएँ।"
        )
        head = f"पाला चेतावनी: आज रात आपके इलाके में पाला पड़ने का खतरा {level} है।"
        crop_line = f" आपकी {crop.name_hi} की फसल अभी {crop.stage_hi} की अवस्था में है।"
        agree = f" {a.n_models} में से {a.agreeing} मौसम मॉडल पाले की ओर इशारा कर रहे हैं।"
        past = f" पिछली {record[1]} चेतावनियों में से {record[0]} के बाद आपके इलाके के किसानों ने पाला देखा।" if record else ""
        foot = " यह IMD की आधिकारिक चेतावनी नहीं है। रोकने के लिए /stop भेजें।"
        when = hour_hi(a.coldest_time)
        low = _crop_low(a)
        temp_t = f" हवा का तापमान {when} के आसपास लगभग {deg_text(a.tmin_median)} तक जा सकता है"
        temp_s = f" हवा का तापमान {when} के आसपास लगभग {_deg_speech_hi(a.tmin_median)} तक जा सकता है"
        temp_t += f", और फसल के पास लगभग {deg_text(low)} तक।" if low is not None else "।"
        temp_s += f", और फसल के पास लगभग {_deg_speech_hi(low)} तक।" if low is not None else "।"
        cold = COLD_LINE["hi"] if _cold_night(a) else ""
        text = head + temp_t + sky + crop_line + agree + " " + advice + cold + past + foot
        speech = head + temp_s + sky + crop_line + " " + advice + cold + past + " यह IMD की आधिकारिक चेतावनी नहीं है।"
        return Message("hi", text, speech)
    if lang == "pa":
        level = "ਜ਼ਿਆਦਾ" if a.level is Level.HIGH else "ਦਰਮਿਆਨਾ"
        sky = " ਅਸਮਾਨ ਸਾਫ਼ ਅਤੇ ਹਵਾ ਸ਼ਾਂਤ ਰਹੇਗੀ।" if a.clear_calm else ""
        advice = (
            "ਮੀਂਹ ਦੀ ਸੰਭਾਵਨਾ ਹੈ, ਇਸ ਲਈ ਵੱਖਰਾ ਪਾਣੀ ਨਾ ਲਾਓ।"
            if _rain_expected(a)
            else "IMD ਦੀ ਸਲਾਹ: ਅੱਜ ਸ਼ਾਮ ਖੇਤ ਨੂੰ ਹਲਕਾ ਪਾਣੀ ਲਾਓ।"
        )
        head = f"ਕੋਰੇ ਦੀ ਚੇਤਾਵਨੀ: ਅੱਜ ਰਾਤ ਤੁਹਾਡੇ ਇਲਾਕੇ ਵਿੱਚ ਕੋਰਾ ਪੈਣ ਦਾ ਖ਼ਤਰਾ {level} ਹੈ।"
        low = _crop_low(a)
        temp = f" ਹਵਾ ਦਾ ਤਾਪਮਾਨ {hour_pa(a.coldest_time)} ਦੇ ਆਸ-ਪਾਸ ਲਗਭਗ {deg_text(a.tmin_median)} ਤੱਕ ਜਾ ਸਕਦਾ ਹੈ"
        temp += f", ਅਤੇ ਫ਼ਸਲ ਕੋਲ ਲਗਭਗ {deg_text(low)} ਤੱਕ।" if low is not None else "।"
        crop_line = f" ਤੁਹਾਡੀ {crop.name_pa or crop.name_hi} ਦੀ ਫ਼ਸਲ ਹੁਣ {crop.stage_pa or crop.stage_hi} ਦੀ ਹਾਲਤ ਵਿੱਚ ਹੈ।"
        agree = f" {a.n_models} ਵਿੱਚੋਂ {a.agreeing} ਮੌਸਮ ਮਾਡਲ ਕੋਰੇ ਵੱਲ ਇਸ਼ਾਰਾ ਕਰ ਰਹੇ ਹਨ।"
        past = f" ਪਿਛਲੀਆਂ {record[1]} ਚੇਤਾਵਨੀਆਂ ਵਿੱਚੋਂ {record[0]} ਤੋਂ ਬਾਅਦ ਤੁਹਾਡੇ ਇਲਾਕੇ ਦੇ ਕਿਸਾਨਾਂ ਨੇ ਕੋਰਾ ਵੇਖਿਆ।" if record else ""
        foot = " ਇਹ IMD ਦੀ ਸਰਕਾਰੀ ਚੇਤਾਵਨੀ ਨਹੀਂ ਹੈ। ਰੋਕਣ ਲਈ /stop ਭੇਜੋ।"
        cold = COLD_LINE["pa"] if _cold_night(a) else ""
        text = head + temp + sky + crop_line + agree + " " + advice + cold + past + foot
        return Message("pa", text, frost_alert(a, crop, "hi", record).speech)
    if lang == "en":
        level = "high" if a.level is Level.HIGH else "moderate"
        sky = " The sky will be clear and the wind calm." if a.clear_calm else ""
        advice = (
            "Rain is expected, so skip extra irrigation."
            if _rain_expected(a)
            else "IMD advice: give the field light irrigation this evening."
        )
        head = f"Frost warning: the risk of frost in your area tonight is {level}."
        when = hour_en(a.coldest_time)
        low = _crop_low(a)
        temp_t = f" The air may fall to about {deg_text(a.tmin_median)} around {when}"
        temp_s = f" The air may fall to about {_deg_speech_en(a.tmin_median)} around {when}"
        temp_t += f", and to about {deg_text(low)} at crop height." if low is not None else "."
        temp_s += f", and to about {_deg_speech_en(low)} at crop height." if low is not None else "."
        crop_line = f" Your {crop.name_en.lower()} is at the {crop.stage_en} stage."
        agree = f" {a.agreement_text} point to frost."
        past = f" Farmers near you saw frost after {record[0]} of the last {record[1]} warnings." if record else ""
        foot = " This is not an official IMD warning. Send /stop to stop."
        cold = COLD_LINE["en"] if _cold_night(a) else ""
        text = head + temp_t + sky + crop_line + agree + " " + advice + cold + past + foot
        speech = head + temp_s + sky + crop_line + " " + advice + cold + past + " This is not an official IMD warning."
        return Message("en", text, speech)
    raise ValueError(f"unsupported language: {lang!r}")


def not_sure(lang: str = "hi") -> Message:
    if lang == "hi":
        text = (
            "पाला: आज रात का अनुमान साफ़ नहीं है, मौसम मॉडल अलग-अलग बात कह रहे हैं। "
            "रात 8 बजे /status भेजकर फिर देखें। यह IMD की आधिकारिक चेतावनी नहीं है।"
        )
        speech = (
            "पाला: आज रात का अनुमान साफ़ नहीं है, मौसम मॉडल अलग-अलग बात कह रहे हैं। "
            "रात आठ बजे फिर देखें। यह IMD की आधिकारिक चेतावनी नहीं है।"
        )
        return Message("hi", text, speech)
    if lang == "pa":
        text = (
            "ਪਾਲਾ: ਅੱਜ ਰਾਤ ਦਾ ਅਨੁਮਾਨ ਸਾਫ਼ ਨਹੀਂ, ਮੌਸਮ ਮਾਡਲ ਵੱਖ-ਵੱਖ ਗੱਲ ਕਹਿ ਰਹੇ ਹਨ। "
            "ਰਾਤ 8 ਵਜੇ /status ਭੇਜ ਕੇ ਫਿਰ ਵੇਖੋ। ਇਹ IMD ਦੀ ਸਰਕਾਰੀ ਚੇਤਾਵਨੀ ਨਹੀਂ ਹੈ।"
        )
        return Message("pa", text, not_sure("hi").speech)
    if lang == "en":
        text = (
            "Paala: tonight's forecast is unclear; the weather models disagree. "
            "Send /status at 8 PM to check again. This is not an official IMD warning."
        )
        return Message("en", text, text.replace("Send /status at 8 PM to check again", "Check again at 8 PM"))
    raise ValueError(f"unsupported language: {lang!r}")

"""Chat wording for sign-up and commands, in Hindi, Punjabi (Gurmukhi) and English. Alerts live in `messages.py`.

Hand-written, not machine translated. A native Hindi reader and a native Punjabi reader should check every line
before the demo. Punjabi uses ਕੋਰਾ for frost, the everyday word in Punjab; the bot's name stays Paala.
"""

from __future__ import annotations

from common.crops import CROPS

MONTHS = {
    "hi": (
        "जनवरी",
        "फ़रवरी",
        "मार्च",
        "अप्रैल",
        "मई",
        "जून",
        "जुलाई",
        "अगस्त",
        "सितंबर",
        "अक्टूबर",
        "नवंबर",
        "दिसंबर",
    ),
    "pa": (
        "ਜਨਵਰੀ",
        "ਫ਼ਰਵਰੀ",
        "ਮਾਰਚ",
        "ਅਪ੍ਰੈਲ",
        "ਮਈ",
        "ਜੂਨ",
        "ਜੁਲਾਈ",
        "ਅਗਸਤ",
        "ਸਤੰਬਰ",
        "ਅਕਤੂਬਰ",
        "ਨਵੰਬਰ",
        "ਦਸੰਬਰ",
    ),
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
}

POWER_WINDOWS = ("evening", "night", "morning", "none")

TEXT: dict[str, dict[str, str]] = {
    "hi": {
        "consent": (
            "पाला आपको सिर्फ़ उन रातों में बताएगा जब आपके इलाके में पाला पड़ने का खतरा हो।\n\n"
            "इसके लिए हम ये रखेंगे: आपके खेत की जगह, फ़सल, बुआई का महीना, और आपके जवाब। "
            "ये किसी और को नहीं दिए जाते। रोकने के लिए /stop और सब मिटाने के लिए /delete भेजें।\n\n"
            "यह IMD की आधिकारिक चेतावनी नहीं है। क्या आप सहमत हैं?"
        ),
        "agree": "हाँ, सहमत हूँ",
        "disagree": "नहीं",
        "declined": "ठीक है, कुछ भी नहीं रखा गया। कभी भी /start भेजकर फिर शुरू करें।",
        "ask_location": "नीचे के बटन से अपने खेत की जगह भेजें (खेत पर खड़े होकर भेजें तो सबसे अच्छा)।",
        "location_button": "📍 खेत की जगह भेजें",
        "outside": "यह जगह भारत के बाहर लगती है। कृपया अपने खेत की जगह भेजें।",
        "ask_crop": "आपकी मुख्य फ़सल कौन सी है?",
        "ask_sow": "बुआई किस महीने में हुई थी?",
        "ask_power": "आप खेत में पानी कब लगा पाते हैं (बिजली कब आती है)?",
        "power_evening": "शाम",
        "power_night": "रात",
        "power_morning": "सुबह",
        "power_none": "पानी नहीं लगा सकते",
        "done": (
            "हो गया। {crop}, बुआई {month}।\n\n"
            "पाला शाम 5 बजे तक सिर्फ़ खतरे वाली रातों में बोलेगा। ज़्यादातर रातें चुप रहेगा। "
            "चेतावनी आपके इलाके (लगभग 25 किमी) के लिए होती है, ठीक आपके खेत के लिए नहीं।\n\n"
            "/status: आज रात का हाल · /why: पूरा हिसाब · /stop: रोकें · /delete: सब मिटाएँ"
        ),
        "resumed": "पाला फिर से चालू है। आपको खतरे वाली रातों में संदेश मिलेगा।",
        "stopped": "पाला रोक दिया गया। फिर से शुरू करने के लिए /start भेजें।",
        "deleted": "आपकी सारी जानकारी मिटा दी गई।",
        "not_ready": "पहले साइन-अप पूरा करें। /start भेजें।",
        "status_pending": "आज रात का अनुमान अभी तैयार नहीं है। यह शाम करीब 4:30 बजे आता है।",
        "status_none": "आज रात आपके इलाके में पाले का खतरा नहीं दिखता।",
        "status_medium": "आज रात आपके इलाके में पाले का खतरा मध्यम है।",
        "status_high": "आज रात आपके इलाके में पाले का खतरा ज़्यादा है।",
        "status_not_sure": "आज रात का अनुमान साफ़ नहीं है, मौसम मॉडल अलग-अलग बात कह रहे हैं।",
        "status_detail": "{n_models} में से {agreeing} मौसम मॉडल पाले की ओर इशारा कर रहे हैं। सबसे कम तापमान लगभग {t}।",
        "help": "/status: आज रात का हाल · /why: पूरा हिसाब · /stop: रोकें · /start: फिर शुरू करें · /delete: सब मिटाएँ",
        "feedback_thanks": "धन्यवाद। आपका जवाब पाला को बेहतर बनाने में मदद करेगा।",
        "morning": "क्या आज सुबह आपके खेत में पाला दिखा?",
        "yes": "हाँ",
        "no": "नहीं",
        "unsure": "पता नहीं",
    },
    "pa": {
        "consent": (
            "ਪਾਲਾ ਤੁਹਾਨੂੰ ਸਿਰਫ਼ ਉਨ੍ਹਾਂ ਰਾਤਾਂ ਨੂੰ ਦੱਸੇਗਾ ਜਦੋਂ ਤੁਹਾਡੇ ਇਲਾਕੇ ਵਿੱਚ ਕੋਰਾ ਪੈਣ ਦਾ ਖ਼ਤਰਾ ਹੋਵੇ।\n\n"
            "ਇਸ ਲਈ ਅਸੀਂ ਇਹ ਰੱਖਾਂਗੇ: ਤੁਹਾਡੇ ਖੇਤ ਦੀ ਥਾਂ, ਫ਼ਸਲ, ਬਿਜਾਈ ਦਾ ਮਹੀਨਾ ਅਤੇ ਤੁਹਾਡੇ ਜਵਾਬ। "
            "ਇਹ ਕਿਸੇ ਹੋਰ ਨੂੰ ਨਹੀਂ ਦਿੱਤੇ ਜਾਂਦੇ। ਰੋਕਣ ਲਈ /stop ਅਤੇ ਸਭ ਮਿਟਾਉਣ ਲਈ /delete ਭੇਜੋ।\n\n"
            "ਇਹ IMD ਦੀ ਸਰਕਾਰੀ ਚੇਤਾਵਨੀ ਨਹੀਂ ਹੈ। ਕੀ ਤੁਸੀਂ ਸਹਿਮਤ ਹੋ?"
        ),
        "agree": "ਹਾਂ, ਸਹਿਮਤ ਹਾਂ",
        "disagree": "ਨਹੀਂ",
        "declined": "ਠੀਕ ਹੈ, ਕੁਝ ਵੀ ਨਹੀਂ ਰੱਖਿਆ ਗਿਆ। ਕਦੇ ਵੀ /start ਭੇਜ ਕੇ ਦੁਬਾਰਾ ਸ਼ੁਰੂ ਕਰੋ।",
        "ask_location": "ਹੇਠਲੇ ਬਟਨ ਨਾਲ ਆਪਣੇ ਖੇਤ ਦੀ ਥਾਂ ਭੇਜੋ (ਖੇਤ ਵਿੱਚ ਖੜ੍ਹ ਕੇ ਭੇਜੋ ਤਾਂ ਸਭ ਤੋਂ ਵਧੀਆ)।",
        "location_button": "📍 ਖੇਤ ਦੀ ਥਾਂ ਭੇਜੋ",
        "outside": "ਇਹ ਥਾਂ ਭਾਰਤ ਤੋਂ ਬਾਹਰ ਲੱਗਦੀ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਆਪਣੇ ਖੇਤ ਦੀ ਥਾਂ ਭੇਜੋ।",
        "ask_crop": "ਤੁਹਾਡੀ ਮੁੱਖ ਫ਼ਸਲ ਕਿਹੜੀ ਹੈ?",
        "ask_sow": "ਬਿਜਾਈ ਕਿਹੜੇ ਮਹੀਨੇ ਹੋਈ ਸੀ?",
        "ask_power": "ਤੁਸੀਂ ਖੇਤ ਨੂੰ ਪਾਣੀ ਕਦੋਂ ਲਾ ਸਕਦੇ ਹੋ (ਬਿਜਲੀ ਕਦੋਂ ਆਉਂਦੀ ਹੈ)?",
        "power_evening": "ਸ਼ਾਮ",
        "power_night": "ਰਾਤ",
        "power_morning": "ਸਵੇਰ",
        "power_none": "ਪਾਣੀ ਨਹੀਂ ਲਾ ਸਕਦੇ",
        "done": (
            "ਹੋ ਗਿਆ। {crop}, ਬਿਜਾਈ {month}।\n\n"
            "ਪਾਲਾ ਸ਼ਾਮ 5 ਵਜੇ ਤੱਕ ਸਿਰਫ਼ ਖ਼ਤਰੇ ਵਾਲੀਆਂ ਰਾਤਾਂ ਨੂੰ ਬੋਲੇਗਾ। ਬਹੁਤੀਆਂ ਰਾਤਾਂ ਚੁੱਪ ਰਹੇਗਾ। "
            "ਚੇਤਾਵਨੀ ਤੁਹਾਡੇ ਇਲਾਕੇ (ਲਗਭਗ 25 ਕਿਲੋਮੀਟਰ) ਲਈ ਹੁੰਦੀ ਹੈ, ਠੀਕ ਤੁਹਾਡੇ ਖੇਤ ਲਈ ਨਹੀਂ। "
            "ਲਿਖਤ ਪੰਜਾਬੀ ਵਿੱਚ ਆਵੇਗੀ, ਆਵਾਜ਼ ਵਾਲਾ ਸੁਨੇਹਾ ਹਿੰਦੀ ਵਿੱਚ।\n\n"
            "/status: ਅੱਜ ਰਾਤ ਦਾ ਹਾਲ · /why: ਪੂਰਾ ਹਿਸਾਬ · /stop: ਰੋਕੋ · /delete: ਸਭ ਮਿਟਾਓ"
        ),
        "resumed": "ਪਾਲਾ ਫਿਰ ਚਾਲੂ ਹੈ। ਖ਼ਤਰੇ ਵਾਲੀਆਂ ਰਾਤਾਂ ਨੂੰ ਤੁਹਾਨੂੰ ਸੁਨੇਹਾ ਮਿਲੇਗਾ।",
        "stopped": "ਪਾਲਾ ਰੋਕ ਦਿੱਤਾ ਗਿਆ। ਦੁਬਾਰਾ ਸ਼ੁਰੂ ਕਰਨ ਲਈ /start ਭੇਜੋ।",
        "deleted": "ਤੁਹਾਡੀ ਸਾਰੀ ਜਾਣਕਾਰੀ ਮਿਟਾ ਦਿੱਤੀ ਗਈ।",
        "not_ready": "ਪਹਿਲਾਂ ਸਾਈਨ-ਅੱਪ ਪੂਰਾ ਕਰੋ। /start ਭੇਜੋ।",
        "status_pending": "ਅੱਜ ਰਾਤ ਦਾ ਅਨੁਮਾਨ ਅਜੇ ਤਿਆਰ ਨਹੀਂ। ਇਹ ਸ਼ਾਮ ਲਗਭਗ 4:30 ਵਜੇ ਆਉਂਦਾ ਹੈ।",
        "status_none": "ਅੱਜ ਰਾਤ ਤੁਹਾਡੇ ਇਲਾਕੇ ਵਿੱਚ ਕੋਰੇ ਦਾ ਖ਼ਤਰਾ ਨਹੀਂ ਦਿਸਦਾ।",
        "status_medium": "ਅੱਜ ਰਾਤ ਤੁਹਾਡੇ ਇਲਾਕੇ ਵਿੱਚ ਕੋਰੇ ਦਾ ਖ਼ਤਰਾ ਦਰਮਿਆਨਾ ਹੈ।",
        "status_high": "ਅੱਜ ਰਾਤ ਤੁਹਾਡੇ ਇਲਾਕੇ ਵਿੱਚ ਕੋਰੇ ਦਾ ਖ਼ਤਰਾ ਜ਼ਿਆਦਾ ਹੈ।",
        "status_not_sure": "ਅੱਜ ਰਾਤ ਦਾ ਅਨੁਮਾਨ ਸਾਫ਼ ਨਹੀਂ, ਮੌਸਮ ਮਾਡਲ ਵੱਖ-ਵੱਖ ਗੱਲ ਕਹਿ ਰਹੇ ਹਨ।",
        "status_detail": "{n_models} ਵਿੱਚੋਂ {agreeing} ਮੌਸਮ ਮਾਡਲ ਕੋਰੇ ਵੱਲ ਇਸ਼ਾਰਾ ਕਰ ਰਹੇ ਹਨ। ਸਭ ਤੋਂ ਘੱਟ ਤਾਪਮਾਨ ਲਗਭਗ {t}।",
        "help": "/status: ਅੱਜ ਰਾਤ ਦਾ ਹਾਲ · /why: ਪੂਰਾ ਹਿਸਾਬ · /stop: ਰੋਕੋ · /start: ਫਿਰ ਸ਼ੁਰੂ ਕਰੋ · /delete: ਸਭ ਮਿਟਾਓ",
        "feedback_thanks": "ਧੰਨਵਾਦ। ਤੁਹਾਡਾ ਜਵਾਬ ਪਾਲਾ ਨੂੰ ਬਿਹਤਰ ਬਣਾਉਣ ਵਿੱਚ ਮਦਦ ਕਰੇਗਾ।",
        "morning": "ਕੀ ਅੱਜ ਸਵੇਰੇ ਤੁਹਾਡੇ ਖੇਤ ਵਿੱਚ ਕੋਰਾ ਦਿਸਿਆ?",
        "yes": "ਹਾਂ",
        "no": "ਨਹੀਂ",
        "unsure": "ਪਤਾ ਨਹੀਂ",
    },
    "en": {
        "consent": (
            "Paala tells you only on nights when frost is likely in your area.\n\n"
            "To do that it keeps your field's location, crop, sowing month and your replies. "
            "They are not shared with anyone. Send /stop to stop and /delete to erase everything.\n\n"
            "This is not an official IMD warning. Do you agree?"
        ),
        "agree": "Yes, I agree",
        "disagree": "No",
        "declined": "OK, nothing was kept. Send /start any time to begin again.",
        "ask_location": "Use the button below to send your field's location (best sent while standing in the field).",
        "location_button": "📍 Send field location",
        "outside": "That location looks outside India. Please send your field's location.",
        "ask_crop": "What is your main crop?",
        "ask_sow": "Which month was it sown?",
        "ask_power": "When can you irrigate (when is the power on)?",
        "power_evening": "Evening",
        "power_night": "Night",
        "power_morning": "Morning",
        "power_none": "Can't irrigate",
        "done": (
            "All set. {crop}, sown in {month}.\n\n"
            "Paala speaks up by 5 PM only on risky nights and stays quiet most nights. "
            "Warnings are for your area (about 25 km), not your exact field.\n\n"
            "/status: tonight · /why: the reasons · /stop: pause · /delete: erase everything"
        ),
        "resumed": "Paala is on again. You'll hear from it on risky nights.",
        "stopped": "Paala is paused. Send /start to turn it back on.",
        "deleted": "Everything about you has been erased.",
        "not_ready": "Finish signing up first. Send /start.",
        "status_pending": "Tonight's forecast isn't ready yet. It comes around 4:30 PM.",
        "status_none": "No frost risk in your area tonight.",
        "status_medium": "Moderate frost risk in your area tonight.",
        "status_high": "High frost risk in your area tonight.",
        "status_not_sure": "Tonight's forecast is unclear; the weather models disagree.",
        "status_detail": "{agreeing} of {n_models} weather models point to frost. Lowest temperature about {t}.",
        "help": "/status: tonight · /why: the reasons · /stop: pause · /start: resume · /delete: erase everything",
        "feedback_thanks": "Thank you. Your answer helps Paala get better.",
        "morning": "Did you see frost on your field this morning?",
        "yes": "Yes",
        "no": "No",
        "unsure": "Not sure",
    },
}
LANG_PROMPT = "भाषा चुनें / ਭਾਸ਼ਾ ਚੁਣੋ / Choose your language"
LANG_BUTTONS = (("हिन्दी", "lang:hi"), ("ਪੰਜਾਬੀ", "lang:pa"), ("English", "lang:en"))


def t(lang: str, key: str, **kw: object) -> str:
    return TEXT.get(lang, TEXT["hi"])[key].format(**kw)


def crop_name(lang: str, key: str) -> str:
    c = CROPS[key]
    return {"hi": c.name_hi, "pa": c.name_pa}.get(lang) or c.name_en

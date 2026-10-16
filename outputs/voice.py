# outputs/voice.py

import re
import requests
import unicodedata
import logging
from io import BytesIO
from html import unescape
import streamlit as st
from gtts import gTTS

try:
    import speech_recognition as sr
except ImportError:
    sr = None

from config.settings import (
    COUNTRIES_BY_CONTINENT,
    PREPAREDNESS_LEVELS,
    VOICE_USER_AGENT,
    NOMINATIM_SEARCH_URL,
    GOOGLE_TRANSLATE_URL,
    MYMEMORY_TRANSLATE_URL
)

def _normalized_place(value):
    value = unicodedata.normalize("NFKD", value or "")
    return re.sub(r"[^a-z0-9]", "", value.lower())

def _canonical_country_and_continent(country_name):
    aliases = {
        "unitedstatesofamerica": "United States",
        "russianfederation": "Russia",
        "republicofkorea": "South Korea",
        "korearepublicof": "South Korea",
        "czechia": "Czech Republic",
        "cotedivoire": "Ivory Coast",
        "turkiye": "Turkey",
        "unitedrepublicoftanzania": "Tanzania",
    }
    wanted = aliases.get(_normalized_place(country_name), country_name)
    wanted_normalized = _normalized_place(wanted)
    for continent, countries in COUNTRIES_BY_CONTINENT.items():
        for country in countries:
            if _normalized_place(country) == wanted_normalized:
                return country, continent
    return country_name, None

@st.cache_data(ttl=86400, show_spinner=False)
def resolve_spoken_location(spoken_place):
    """Resolve speech such as 'Dhalai, Tripura, India' into the four tiers."""
    response = requests.get(
        NOMINATIM_SEARCH_URL,
        params={
            "q": spoken_place, "format": "jsonv2", "addressdetails": 1,
            "limit": 1, "accept-language": "en",
        },
        headers={"User-Agent": VOICE_USER_AGENT},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or not payload:
        return None

    address = payload[0].get("address") or {}
    if not isinstance(address, dict):
        return None
    country, continent = _canonical_country_and_continent(address.get("country"))
    state = address.get("state") or address.get("region")
    district = (
        address.get("state_district") or address.get("county")
        or address.get("city_district") or address.get("city")
        or address.get("town") or address.get("municipality")
        or address.get("village")
    )
    if not all((continent, country, state, district)):
        return None
    return {
        "continent": continent, "country": country,
        "state": state, "district": district,
    }

def transcribe_location_audio(audio_bytes, language_code):
    if sr is None:
        raise RuntimeError("SpeechRecognition is not installed")
    recognizer = sr.Recognizer()
    with sr.AudioFile(BytesIO(audio_bytes)) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=language_code).strip()

def get_preparedness_level(analysis):
    return PREPAREDNESS_LEVELS.get(analysis["overall_risk"], PREPAREDNESS_LEVELS["LOW"])

def get_recommendation_bullets(analysis):
    """Dynamic, hazard-specific recommendations for text and audio."""
    a = analysis
    bullets = []

    if a["earthquake_risk"] == "HIGH":
        mag_note = f" (magnitude {a['best_eq'][1]})" if a["best_eq"] else ""
        bullets.append(
            f"High earthquake risk detected{mag_note}: move immediately to open, structurally "
            "safe areas and avoid damaged or weakened buildings."
        )
    elif a["earthquake_risk"] == "MEDIUM":
        bullets.append("Moderate earthquake activity detected: stay alert for aftershocks and avoid unsafe or older structures.")

    if a["flood_risk"] == "HIGH":
        bullets.append(
            f"High flood risk detected ({round(a['rainfall'], 1)} mm rainfall in the last 6 hours): "
            "evacuate low-lying areas immediately and move to higher ground."
        )
    elif a["flood_risk"] == "MEDIUM":
        bullets.append("Moderate flood risk detected: monitor rising water levels closely and prepare an evacuation plan.")
    elif a["flood_risk"] == "LOW":
        bullets.append("Low flood risk detected: remain cautious of localized flooding, especially in low-lying zones.")

    if a["volcano_risk"] == "HIGH":
        bullets.append("Volcanic activity detected nearby: follow official evacuation orders and avoid ashfall exposure.")

    risk_driven_count = len(bullets)

    if a["mas_active"]:
        if a["hospitals"]:
            nearest = a["hospitals"][0]
            bullets.append(
                f"Nearest hospital identified: {nearest['name']} ({nearest['distance_km']} km away) — "
                "keep this location on hand."
            )
        bullets.append(
            f"Follow the recommended safe evacuation route, proceeding via: "
            f"{', then '.join(a['safe_path'])}."
        )

    bullets.append("Stay tuned to official government and disaster management channels for updates.")
    bullets.append("Keep an emergency kit ready with essential supplies, water, and medication.")

    if risk_driven_count == 0 and not a["mas_active"]:
        bullets.insert(0, "No immediate action is required. Continue normal activities while staying informed.")

    return bullets

def get_conclusion_text(analysis):
    a = analysis
    level_label, level_desc = get_preparedness_level(a)
    mobilization = (
        "Emergency response resources have been identified and are detailed in this report."
        if a["mas_active"] else
        "No emergency mobilization is currently required."
    )
    return (
        f"Overall, {a['district']} is currently assessed at {a['overall_risk']} disaster risk, "
        f"corresponding to a preparedness level of {level_label}. {level_desc} {mobilization} "
        "Continued monitoring is advised as conditions may change. Stay safe and prepared."
    )

def get_executive_summary(analysis):
    a = analysis
    if a["mas_active"]:
        activation = (
            f"The emergency response system has been activated, identifying {len(a['hospitals'])} "
            f"hospitals, {len(a['shelters'])} shelters, and {len(a['food_places'])} food and relief "
            "resources nearby."
        )
    else:
        activation = "Risk levels are currently low and the emergency response system remains on standby."
    return (
        f"This report presents a real-time disaster risk analysis for {a['district']}, {a['state']}, "
        f"{a['country']}. Based on current weather, seismic, and volcanic data, the overall disaster "
        f"risk is assessed as {a['overall_risk']}. {activation}"
    )

def build_audio_narrative(analysis):
    a = analysis
    sentences = [
        f"This is the disaster analysis report for {a['district']}, {a['state']}, {a['country']}, "
        f"generated on {a['current_date']} at {a['current_time']}.",
        f"The location lies in the {a['zone']}, an area typically prone to {', '.join(a['disasters'])}.",
        f"Current weather conditions show a temperature of {a['temperature']} degrees Celsius, "
        f"wind speeds of {a['windspeed']} kilometers per hour, and rainfall of "
        f"{round(a['rainfall'], 1)} millimeters over the past six hours.",
        f"The flood risk for this location is assessed as {a['flood_risk'].lower()}, "
        f"with a flood prediction of {a['flood_prediction'].lower()}.",
    ]

    if a["best_eq"]:
        place_name, magnitude = a["best_eq"]
        sentences.append(
            f"The nearest recorded earthquake occurred near {place_name} with a magnitude of "
            f"{magnitude}, placing the earthquake risk at {a['earthquake_risk'].lower()}."
        )
    else:
        sentences.append("No significant recent earthquake activity was detected nearby.")

    if a["nearby_volcanoes"]:
        sentences.append(f"Volcanic activity was detected nearby, placing the volcano risk at {a['volcano_risk'].lower()}.")
    else:
        sentences.append("No volcanic activity was detected in the surrounding region.")

    sentences.append(
        f"Combining these factors, the overall disaster risk for this location is classified as "
        f"{a['overall_risk'].lower()}."
    )

    if a["mas_active"]:
        sentences.append(
            f"The emergency response system has been activated. {len(a['hospitals'])} hospitals and "
            f"medical facilities, {len(a['shelters'])} shelters, and {len(a['food_places'])} food and "
            f"relief resources were identified within the response radius."
        )
        if a["hospitals"]:
            nearest = a["hospitals"][0]
            sentences.append(
                f"The nearest hospital is {nearest['name']}, approximately {nearest['distance_km']} kilometers away."
            )
        sentences.append(
            "Ambulance stations, police, fire services, blood banks, and coordination with local "
            "non-governmental organizations and rescue teams have also been factored into the response plan."
        )
    else:
        sentences.append("Risk levels are currently low, so the emergency response system remains on standby.")

    sentences.extend(get_recommendation_bullets(a))
    sentences.append(get_conclusion_text(a))

    return " ".join(sentences)

def _sanitize_for_speech(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[*_#>`]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

@st.cache_data(ttl=3600, show_spinner=False)
def _translate_audio_narrative(text, target_language):
    if target_language == "en":
        return text

    def split_chunks(value, limit=450):
        sentences = re.split(r"(?<=[.!?])\s+", value)
        chunks = []
        current = ""
        for sentence in sentences:
            words = sentence.split()
            for word in words:
                candidate = f"{current} {word}".strip()
                if current and len(candidate) > limit:
                    chunks.append(current)
                    current = word
                else:
                    current = candidate
        if current:
            chunks.append(current)
        return chunks

    def google_translate(chunk):
        response = requests.get(
            GOOGLE_TRANSLATE_URL,
            params={"client": "gtx", "sl": "en", "tl": target_language, "dt": "t", "q": chunk},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        translated = "".join(part[0] for part in payload[0] if part and part[0])
        if not translated.strip():
            raise ValueError("Google returned an empty translation")
        return translated

    def mymemory_translate(chunk):
        response = requests.get(
            MYMEMORY_TRANSLATE_URL,
            params={"q": chunk, "langpair": f"en|{target_language}"},
            headers={"User-Agent": VOICE_USER_AGENT},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        translated = unescape(payload.get("responseData", {}).get("translatedText", ""))
        response_status = payload.get("responseStatus", 200)
        if response_status != 200 or not translated.strip():
            detail = payload.get("responseDetails") or "empty translation"
            raise ValueError(f"MyMemory translation failed: {detail}")
        return translated

    translated_parts = []
    google_available = True
    google_error = None
    for chunk in split_chunks(text):
        if google_available:
            try:
                translated_parts.append(google_translate(chunk))
                continue
            except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
                google_available = False
                google_error = exc

        try:
            translated_parts.append(mymemory_translate(chunk))
        except (requests.RequestException, ValueError, KeyError, TypeError) as fallback_error:
            raise RuntimeError(
                "Translation services are temporarily unavailable. Please wait a minute and try again."
            ) from fallback_error

    if google_error:
        logging.warning("Google translation unavailable; used fallback service: %s", google_error)
    return " ".join(translated_parts)

@st.cache_data(ttl=3600, show_spinner=False)
def _synthesize_audio(text, language):
    tts = gTTS(text, lang=language, slow=False)
    mp3_buf = BytesIO()
    tts.write_to_fp(mp3_buf)
    mp3_buf.seek(0)
    return mp3_buf.read()

def generate_audio_report(analysis, language="en"):
    narrative = _sanitize_for_speech(build_audio_narrative(analysis))
    translated_narrative = _translate_audio_narrative(narrative, language)
    return _synthesize_audio(translated_narrative, language)
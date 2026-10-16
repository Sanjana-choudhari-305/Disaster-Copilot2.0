# utils/geo.py

import json
import urllib.request
import requests
import re
import unicodedata
from math import radians, cos, sin, sqrt, atan2, pi
import streamlit as st

from config.settings import (
    WORLD_GEO_JSON_URL,
    OPEN_METEO_GEOCODING_URL,
    COUNTRIES_NOW_BASE_URL,
    CONTINENTS,
    COUNTRIES_BY_CONTINENT,
    FALLBACK_LOCATIONS,
)

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c

def is_near(lat1, lon1, lat2, lon2, threshold_km=1000):
    return haversine_km(lat1, lon1, lat2, lon2) <= threshold_km

@st.cache_data(ttl=600, show_spinner=False)
def load_world_map():
    with urllib.request.urlopen(WORLD_GEO_JSON_URL) as response:
        return json.load(response)

@st.cache_data(ttl=300, show_spinner=False)
def get_coordinates(place, state=None, country=None):
    """Resolve a district/locality and prefer the selected parent regions."""
    response = requests.get(
        OPEN_METEO_GEOCODING_URL,
        params={"name": place, "count": 100, "language": "en", "format": "json"},
        timeout=10,
    ).json()

    if response.get("results"):
        results = response["results"]

        def normalized(value):
            value = unicodedata.normalize("NFKD", value or "")
            return re.sub(r"[^a-z0-9]", "", value.lower())

        selected_country = normalized(country)
        selected_state = normalized(state)

        def match_score(result):
            score = 0
            if selected_country and normalized(result.get("country")) == selected_country:
                score += 4
            if selected_state and normalized(result.get("admin1")) == selected_state:
                score += 3
            if normalized(result.get("name")) == normalized(place):
                score += 2
            return score

        result = max(results, key=match_score)
        lat = result["latitude"]
        lon = result["longitude"]
        resolved_district = place or result.get("name", "Unknown")
        resolved_state = state or result.get("admin1", "Unknown")
        resolved_country = country or result.get("country", "Unknown")
        return lat, lon, resolved_district, resolved_state, resolved_country

    return None, None, None, None, None

@st.cache_data(ttl=86400, show_spinner=False)
def get_countries_by_continent():
    return {
        continent: sorted(set(COUNTRIES_BY_CONTINENT.get(continent, [])))
        for continent in CONTINENTS
    }

@st.cache_data(ttl=86400, show_spinner=False)
def get_states_for_country(country):
    states = []
    try:
        response = requests.post(
            f"{COUNTRIES_NOW_BASE_URL}/countries/states",
            json={"country": country},
            timeout=12,
        )
        response.raise_for_status()
        payload = response.json()
        data = (payload.get("data") or {}) if isinstance(payload, dict) else {}
        state_items = data.get("states", []) if isinstance(data, dict) else []
        states = [
            item["name"]
            for item in state_items
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ]
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        pass

    fallback = []
    for countries in FALLBACK_LOCATIONS.values():
        fallback.extend(countries.get(country, {}).keys())
    return sorted(set(states) | set(fallback))

@st.cache_data(ttl=86400, show_spinner=False)
def get_districts_for_state(country, state):
    districts = []
    try:
        response = requests.post(
            f"{COUNTRIES_NOW_BASE_URL}/countries/state/cities",
            json={"country": country, "state": state},
            timeout=12,
        )
        response.raise_for_status()
        payload = response.json()
        data = (payload.get("data") or []) if isinstance(payload, dict) else []
        districts = [item for item in data if isinstance(item, str)] if isinstance(data, list) else []
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        pass

    fallback = []
    for countries in FALLBACK_LOCATIONS.values():
        fallback.extend(countries.get(country, {}).get(state, []))
    return sorted(set(districts) | set(fallback))
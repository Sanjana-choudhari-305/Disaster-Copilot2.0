# resources/discovery.py

import time
import requests
import streamlit as st

from config.settings import (
    USER_AGENT,
    OVERPASS_ENDPOINTS,
    OVERPASS_REQUEST_TIMEOUT_S,
    OVERPASS_TOTAL_BUDGET_S,
    _FOOD_TYPE_LABELS,
    CATEGORY_LABELS,
)
from utils.geo import haversine_km


@st.cache_data(ttl=600, show_spinner=False)
def _run_overpass_query(query):
    """Shared Overpass request helper. Uses POST with an explicit
    User-Agent. A short per-request timeout plus an overall time budget
    guarantees we never block the dashboard waiting on a slow/dead
    endpoint — once the budget runs out we raise immediately so the
    caller can fall back to simulated data."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }

    start = time.monotonic()
    last_exc = RuntimeError("No Overpass endpoint was attempted")

    for url in OVERPASS_ENDPOINTS:
        remaining = OVERPASS_TOTAL_BUDGET_S - (time.monotonic() - start)
        if remaining <= 0.5:
            break
        try:
            response = requests.post(
                url.strip(), data={"data": query}, headers=headers,
                timeout=min(OVERPASS_REQUEST_TIMEOUT_S, remaining),
            )
            response.raise_for_status()
            return response.json().get("elements", [])
        except requests.exceptions.RequestException as e:
            last_exc = e
            continue

    raise last_exc


def _classify_osm_element(tags):
    amenity = tags.get("amenity")
    if amenity in ("hospital", "clinic", "pharmacy"):
        return "hospital"
    if amenity in ("restaurant", "cafe", "fast_food", "marketplace"):
        return "food"
    if tags.get("shop") == "supermarket":
        return "food"
    if tags.get("social_facility") == "shelter" or tags.get("emergency") == "assembly_point":
        return "shelter"
    if amenity == "police":
        return "police_station"
    if amenity == "fire_station":
        return "fire_station"
    if tags.get("healthcare") == "blood_donation" or amenity == "blood_bank":
        return "blood_bank"
    if tags.get("emergency") == "ambulance_station":
        return "ambulance_station"
    return None


def _food_type(tags):
    return (
        tags.get("amenity")
        or tags.get("shop")
        or tags.get("social_facility")
        or tags.get("emergency")
        or "other"
    )


def _build_resource_record(tags, category, r_lat, r_lon, lat, lon):
    if category == "hospital":
        type_label = tags.get("amenity", "hospital")
    elif category == "food":
        type_label = _FOOD_TYPE_LABELS.get(_food_type(tags), "Food Resource")
    elif category == "shelter":
        type_label = "Relief Shelter"
    else:
        type_label = CATEGORY_LABELS.get(category, category.replace("_", " ").title())

    return {
        "name": tags.get("name", f"Unnamed {type_label}"),
        "type": type_label,
        "address": _format_address(tags),
        "contact": _format_contact(tags),
        "lat": r_lat,
        "lon": r_lon,
        "distance_km": round(haversine_km(lat, lon, r_lat, r_lon), 1),
        "source": "live",
    }


def _build_master_overpass_query(lat, lon):
    """One query covering every live-fetchable category. Radii are kept
    modest to keep Overpass' own server-side processing fast, which
    matters as much as our client-side timeout for hitting a 2-3s feel."""
    return f"""
    [out:json][timeout:20];
    (
      node["amenity"~"hospital|clinic|pharmacy"](around:25000,{lat},{lon});
      way["amenity"~"hospital|clinic|pharmacy"](around:25000,{lat},{lon});
      node["amenity"~"restaurant|cafe|fast_food|marketplace"](around:20000,{lat},{lon});
      way["amenity"~"restaurant|cafe|fast_food|marketplace"](around:20000,{lat},{lon});
      node["shop"="supermarket"](around:20000,{lat},{lon});
      node["social_facility"="shelter"](around:20000,{lat},{lon});
      node["emergency"="assembly_point"](around:20000,{lat},{lon});
      node["amenity"="police"](around:15000,{lat},{lon});
      node["amenity"="fire_station"](around:15000,{lat},{lon});
      node["healthcare"="blood_donation"](around:15000,{lat},{lon});
      node["amenity"="blood_bank"](around:15000,{lat},{lon});
      node["emergency"="ambulance_station"](around:15000,{lat},{lon});
    );
    out center tags;
    """


@st.cache_data(ttl=600, show_spinner=False)
def fetch_all_live_resources(lat, lon):
    """Fetches and classifies all live resource categories in a single
    Overpass round-trip. Returns (buckets, error) where buckets is a
    dict of category -> sorted list of normalized records. On any
    failure (timeout, budget exceeded, bad response), returns an empty
    dict + error message so callers can fall straight into simulation
    without retrying."""
    query = _build_master_overpass_query(lat, lon)
    try:
        raw_elements = _run_overpass_query(query)
    except requests.exceptions.Timeout:
        return {}, "Live resource data request timed out."
    except requests.exceptions.RequestException as e:
        return {}, f"Could not reach live resource data service: {e}"
    except ValueError:
        return {}, "Live resource data service returned an unreadable response."

    buckets = {}
    for el in raw_elements:
        tags = el.get("tags", {})
        category = _classify_osm_element(tags)
        if not category:
            continue
        r_lat, r_lon = _element_coords(el)
        if r_lat is None or r_lon is None:
            continue
        buckets.setdefault(category, []).append(
            _build_resource_record(tags, category, r_lat, r_lon, lat, lon)
        )

    for items in buckets.values():
        items.sort(key=lambda r: r["distance_km"])

    return buckets, None


def _format_address(tags):
    parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:suburb") or tags.get("addr:neighbourhood"),
        tags.get("addr:city"),
        tags.get("addr:postcode"),
    ]
    address = ", ".join(p for p in parts if p)
    return address or None


def _format_contact(tags):
    return tags.get("contact:phone") or tags.get("phone") or None


def _element_coords(element):
    if "lat" in element and "lon" in element:
        return element["lat"], element["lon"]
    center = element.get("center")
    if center:
        return center.get("lat"), center.get("lon")
    return None, None


def get_nearby_hospitals(lat, lon):
    """Returns (hospitals, error_message), sourced from the shared
    single-request live fetch."""
    buckets, error = fetch_all_live_resources(lat, lon)
    return buckets.get("hospital", []), error


def get_food_places(lat, lon):
    """Returns (food_places, error_message), sourced from the shared
    single-request live fetch."""
    buckets, error = fetch_all_live_resources(lat, lon)
    return buckets.get("food", []), error


def get_civic_resource(lat, lon, category, radius_m=20000):
    """Returns (items, error_message) for police/fire/blood bank/ambulance
    station categories, sourced from the shared single-request live fetch."""
    buckets, error = fetch_all_live_resources(lat, lon)
    return buckets.get(category, []), error
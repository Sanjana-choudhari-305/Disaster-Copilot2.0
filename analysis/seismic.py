# analysis/seismic.py

import datetime
import logging

import requests
import streamlit as st

from db.fetch_logs import persist_api_fetch
from utils.geo import is_near, haversine_km
from utils.logger import log_error
from analysis.weather import hazard_result
from config.settings import (
    USGS_EARTHQUAKE_URL,
    GDACS_FEED_URL,
    GDACS_USER_AGENT,
    CORE_DANGER_EVENT_TYPES,
    GDACS_ALERT_COLORS,
    GDACS_EVENT_NAMES,
    GDACS_EVENT_ICONS,
)

logger = logging.getLogger(__name__)


def _persist_fetch_log_safely(
    source_name,
    endpoint_name,
    requested_at,
    completed_at,
    status,
    http_status_code,
    records_received,
    error_message,
    raw_response,
):
    try:
        persist_api_fetch(
            source_name=source_name,
            endpoint_name=endpoint_name,
            requested_at=requested_at,
            completed_at=completed_at,
            status=status,
            http_status_code=http_status_code,
            records_received=records_received,
            error_message=error_message,
            raw_response=raw_response,
        )
    except Exception as exc:
        logger.error(
            "Could not persist %s %s fetch log (%s).",
            source_name,
            endpoint_name,
            type(exc).__name__,
        )


def _feature_count(payload):
    features = payload.get("features") if isinstance(payload, dict) else None
    return len(features) if isinstance(features, list) else 0


@st.cache_data(ttl=300, show_spinner=False)
def get_earthquakes():
    requested_at = datetime.datetime.now(datetime.timezone.utc)
    completed_at = requested_at
    response = None
    data = None
    try:
        response = requests.get(USGS_EARTHQUAKE_URL, timeout=10)
        data = response.json()
    except Exception as exc:
        completed_at = datetime.datetime.now(datetime.timezone.utc)
        _persist_fetch_log_safely(
            source_name="USGS",
            endpoint_name="earthquakes",
            requested_at=requested_at,
            completed_at=completed_at,
            status="FAILED",
            http_status_code=response.status_code if response is not None else None,
            records_received=_feature_count(data),
            error_message=f"Request failed: {type(exc).__name__}",
            raw_response=data,
        )
        raise

    completed_at = datetime.datetime.now(datetime.timezone.utc)
    status = "SUCCESS" if response.ok else "FAILED"
    error_message = (
        None if response.ok
        else f"HTTP request failed with status {response.status_code}"
    )
    _persist_fetch_log_safely(
        source_name="USGS",
        endpoint_name="earthquakes",
        requested_at=requested_at,
        completed_at=completed_at,
        status=status,
        http_status_code=response.status_code,
        records_received=_feature_count(data),
        error_message=error_message,
        raw_response=data,
    )
    return data["features"]


@st.cache_data(ttl=300, show_spinner=False)
def get_volcano_alerts():
    try:
        earthquakes = get_earthquakes()
    except Exception:
        return []

    volcano_events = []
    for event in earthquakes:
        place = event["properties"].get("place", "").lower()
        if "volcano" in place or "mount" in place:
            volcano_events.append(event)
    return volcano_events


@st.cache_data(ttl=300, show_spinner=False)
def get_global_danger_locations():
    """Load active worldwide disaster events from the official GDACS feed."""
    requested_at = datetime.datetime.now(datetime.timezone.utc)
    completed_at = requested_at
    response = None
    payload = None
    try:
        response = requests.get(
            GDACS_FEED_URL,
            headers={"User-Agent": GDACS_USER_AGENT},
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        if response is not None and payload is None:
            try:
                payload = response.json()
            except (requests.RequestException, ValueError):
                pass
        completed_at = datetime.datetime.now(datetime.timezone.utc)
        _persist_fetch_log_safely(
            source_name="GDACS",
            endpoint_name="global_danger_feed",
            requested_at=requested_at,
            completed_at=completed_at,
            status="FAILED",
            http_status_code=response.status_code if response is not None else None,
            records_received=_feature_count(payload),
            error_message=f"Request failed: {type(exc).__name__}",
            raw_response=payload,
        )
        raise

    completed_at = datetime.datetime.now(datetime.timezone.utc)
    _persist_fetch_log_safely(
        source_name="GDACS",
        endpoint_name="global_danger_feed",
        requested_at=requested_at,
        completed_at=completed_at,
        status="SUCCESS",
        http_status_code=response.status_code,
        records_received=_feature_count(payload),
        error_message=None,
        raw_response=payload,
    )
    features = payload.get("features", []) if isinstance(payload, dict) else []
    events = []

    for feature in features:
        if not isinstance(feature, dict):
            continue
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        if not isinstance(properties, dict) or not isinstance(geometry, dict):
            continue

        coordinates = geometry.get("coordinates") or []
        while coordinates and isinstance(coordinates[0], list):
            coordinates = coordinates[0]
        if len(coordinates) < 2:
            continue
        try:
            lon, lat = float(coordinates[0]), float(coordinates[1])
        except (TypeError, ValueError):
            continue

        event_type = str(properties.get("eventtype") or "").upper()
        alert_level = str(properties.get("alertlevel") or "Green").title()
        if (
            event_type not in CORE_DANGER_EVENT_TYPES
            or alert_level not in GDACS_ALERT_COLORS
        ):
            continue

        web_link = None
        for link in properties.get("link") or []:
            if isinstance(link, dict) and str(link.get("Key", "")).lower() == "web":
                web_link = str(link.get("Value") or "").replace("http://", "https://")
                break

        severity = properties.get("severity")
        severity_unit = properties.get("severityunit") or ""
        severity_text = f"{severity} {severity_unit}".strip() if severity is not None else "Not reported"
        events.append({
            "event_type": event_type,
            "hazard": GDACS_EVENT_NAMES[event_type],
            "icon": GDACS_EVENT_ICONS[event_type],
            "alert_level": alert_level,
            "country": properties.get("country") or "Location unavailable",
            "title": properties.get("title") or GDACS_EVENT_NAMES[event_type],
            "description": properties.get("description") or "",
            "severity": severity_text,
            "updated": properties.get("todate") or properties.get("fromdate") or "",
            "lat": lat, "lon": lon, "web_link": web_link,
            "color": GDACS_ALERT_COLORS[alert_level],
            "radius": {"Red": 220000, "Orange": 170000, "Green": 110000}[alert_level],
        })

    alert_rank = {"Red": 3, "Orange": 2, "Green": 1}
    events.sort(
        key=lambda event: (alert_rank[event["alert_level"]], event["updated"]),
        reverse=True,
    )
    return events


@st.cache_data(ttl=300, show_spinner=False)
def get_cached_global_danger_feed():
    try:
        return get_global_danger_locations(), None
    except Exception as exc:
        log_error("Could not load the GDACS global danger feed.", exc=exc)
        return [], "The global danger feed is temporarily unavailable."


def get_country_risk_scores(earthquakes):
    country_risk = {}
    for eq in earthquakes:
        place = eq["properties"]["place"]
        mag = eq["properties"].get("mag", 0) or 0
        country = place.split(",")[-1].strip() if "," in place else "Unknown"
        country_risk[country] = country_risk.get(country, 0) + mag
    return country_risk


def _risk_gradient_color(score, max_score):
    if score > 20:
        return [239, 68, 68, 225]   # red: high alert
    if score > 10:
        return [249, 115, 22, 210]  # orange: medium alert
    return [34, 197, 94, 165]       # green: safe / low activity


# =========================================================
#  EARTHQUAKE PREDICTIONS
# =========================================================

def predict_earthquake_activity(earthquakes, lat, lon):
    """Threshold-based estimation for near-term continued seismic activity."""
    nearby = [
        eq for eq in earthquakes
        if is_near(lat, lon, eq["geometry"]["coordinates"][1], eq["geometry"]["coordinates"][0])
    ]
    magnitudes = [eq["properties"].get("mag") or 0 for eq in nearby]
    best_eq = None
    if nearby:
        best = max(nearby, key=lambda eq: eq["properties"].get("mag") or 0)
        best_eq = (best["properties"]["place"], best["properties"].get("mag") or 0)

    significant = [m for m in magnitudes if m >= 4]
    max_mag = max(magnitudes) if magnitudes else 0

    if max_mag >= 6:
        current_level = "HIGH"
    elif max_mag >= 4:
        current_level = "MEDIUM"
    elif max_mag > 0:
        current_level = "LOW"
    else:
        current_level = "NONE"

    reasons = []
    if best_eq:
        reasons.append(f"strongest nearby event: magnitude {best_eq[1]} near {best_eq[0]}")
    reasons.append(f"{len(significant)} earthquake(s) of magnitude 4+ detected nearby in the last 24 hours")

    score = max_mag * 12 + len(significant) * 10
    if score > 70:
        pred_level, window = "HIGH", "elevated aftershock likelihood over the next 24-72 hours"
    elif score > 35:
        pred_level, window = "MEDIUM", "some continued aftershock activity possible over the next few days"
    elif score > 0:
        pred_level, window = "LOW", "minor residual activity possible"
    else:
        pred_level, window = "NONE", "no elevated activity detected"
        reasons = ["No significant earthquakes detected nearby in the last 24 hours"]

    actions = {
        "HIGH": ["Stay clear of damaged structures; aftershocks can cause further collapse", "Keep emergency supplies accessible", "Follow official seismic advisories"],
        "MEDIUM": ["Be prepared for aftershocks", "Secure heavy furniture and check for structural damage"],
        "LOW": ["Stay aware; minor aftershocks are possible"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[pred_level]

    confidence = 60 + (10 if nearby else 0)
    detail = hazard_result(pred_level, score * 1.1, confidence, reasons, window, actions)
    return current_level, best_eq, detail


def _eq_bin_likelihoods(value, bins):
    for upper, p_yes, p_no in bins:
        if upper is None or value < upper:
            return p_yes, p_no
    return bins[-1][1], bins[-1][2]


def bayesian_earthquake_prediction(earthquakes_list, ref_lat, ref_lon):
    """Bayesian posterior estimation for continued aftershock activity."""
    nearby = []
    for eq in earthquakes_list:
        eq_lon, eq_lat = eq["geometry"]["coordinates"][0], eq["geometry"]["coordinates"][1]
        dist_km = haversine_km(ref_lat, ref_lon, eq_lat, eq_lon)
        if dist_km <= 1000:
            mag = eq["properties"].get("mag") or 0
            nearby.append({
                "place": eq["properties"]["place"],
                "mag": mag,
                "distance_km": dist_km,
            })

    magnitudes = [e["mag"] for e in nearby]
    best_eq_local = None
    if nearby:
        best = max(nearby, key=lambda e: e["mag"])
        best_eq_local = (best["place"], best["mag"])

    significant = [e for e in nearby if e["mag"] >= 4]
    max_mag = max(magnitudes) if magnitudes else 0
    nearest_distance = min((e["distance_km"] for e in nearby), default=1000.0)
    freq_count = len(significant)

    # Observed current risk
    if max_mag >= 6:
        current_level_local = "HIGH"
    elif max_mag >= 4:
        current_level_local = "MEDIUM"
    elif max_mag > 0:
        current_level_local = "LOW"
    else:
        current_level_local = "NONE"

    # Bayesian posterior for near-term continued/aftershock activity
    prior_p_activity = 0.12
    prior_odds = prior_p_activity / (1 - prior_p_activity)

    mag_bins = [(3, 0.05, 0.50), (4.5, 0.20, 0.30), (6, 0.40, 0.12), (None, 0.35, 0.05)]
    dist_bins = [(50, 0.45, 0.10), (200, 0.30, 0.25), (500, 0.18, 0.35), (None, 0.10, 0.50)]
    freq_bins = [(1, 0.10, 0.55), (3, 0.25, 0.30), (6, 0.35, 0.10), (None, 0.30, 0.05)]

    p_mag_yes, p_mag_no = _eq_bin_likelihoods(max_mag, mag_bins)
    p_dist_yes, p_dist_no = _eq_bin_likelihoods(nearest_distance, dist_bins)
    p_freq_yes, p_freq_no = _eq_bin_likelihoods(freq_count, freq_bins)

    likelihood_ratio = (
        (p_mag_yes / p_mag_no)
        * (p_dist_yes / p_dist_no)
        * (p_freq_yes / p_freq_no)
    )
    posterior_odds = prior_odds * likelihood_ratio
    posterior_p = posterior_odds / (1 + posterior_odds)
    probability_pct = posterior_p * 100

    reasons = []
    if best_eq_local:
        reasons.append(f"strongest nearby event: magnitude {best_eq_local[1]} near {best_eq_local[0]}")
    if nearby:
        reasons.append(f"nearest significant activity ~{round(nearest_distance, 1)} km away")
    reasons.append(f"{freq_count} earthquake(s) of magnitude 4+ detected nearby in the last 24 hours")

    if probability_pct > 70:
        pred_level, window = "HIGH", "elevated aftershock likelihood over the next 24-72 hours"
    elif probability_pct > 40:
        pred_level, window = "MEDIUM", "some continued aftershock activity possible over the next few days"
    elif probability_pct > 15:
        pred_level, window = "LOW", "minor residual activity possible"
    else:
        pred_level, window = "NONE", "no elevated activity detected"
        reasons = ["No significant earthquakes detected nearby in the last 24 hours"]

    actions = {
        "HIGH": ["Stay clear of damaged structures; aftershocks can cause further collapse", "Keep emergency supplies accessible", "Follow official seismic advisories"],
        "MEDIUM": ["Be prepared for aftershocks", "Secure heavy furniture and check for structural damage"],
        "LOW": ["Stay aware; minor aftershocks are possible"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[pred_level]

    confidence = 60 + (10 if nearby else 0)
    detail_local = hazard_result(pred_level, probability_pct, confidence, reasons, window, actions)
    return current_level_local, best_eq_local, detail_local


# =========================================================
#  VOLCANO PREDICTIONS
# =========================================================

def predict_volcano_activity(nearby_volcanoes, volcanoes_all):
    """Threshold-based estimation for near-term volcanic unrest."""
    count = len(nearby_volcanoes)
    reasons = (
        [f"{count} volcano-linked seismic event(s) detected within 500 km"] if count
        else ["no volcano-linked seismic activity detected within 500 km"]
    )
    current_level = "HIGH" if count else "NONE"

    score = count * 25
    if score > 60:
        pred_level, window = "HIGH", "unrest likely continuing over the next few days"
    elif score > 25:
        pred_level, window = "MEDIUM", "possible continued unrest this week"
    elif score > 0:
        pred_level, window = "LOW", "isolated activity, low continuation likelihood"
    else:
        pred_level, window = "NONE", "no unrest indicated"

    actions = {
        "HIGH": ["Follow official volcanic activity advisories closely", "Avoid areas prone to ashfall or pyroclastic hazards", "Prepare evacuation supplies (masks, goggles)"],
        "MEDIUM": ["Monitor local volcanic activity bulletins"],
        "LOW": ["Stay aware of regional volcanic monitoring updates"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[pred_level]

    confidence = 55 + (10 if volcanoes_all else 0)
    detail = hazard_result(pred_level, score * 1.1, confidence, reasons, window, actions)
    return current_level, detail


def _volcano_bin_likelihoods(value, bins):
    for upper, p_yes, p_no in bins:
        if upper is None or value < upper:
            return p_yes, p_no
    return bins[-1][1], bins[-1][2]


def bayesian_volcano_prediction(nearby_volcano_events, all_volcano_events, ref_lat, ref_lon):
    """Bayesian posterior estimation for near-term continued volcanic unrest."""
    count = len(nearby_volcano_events)
    magnitudes = [v["properties"].get("mag") or 0 for v in nearby_volcano_events]
    max_mag = max(magnitudes) if magnitudes else 0
    distances = [
        haversine_km(ref_lat, ref_lon, v["geometry"]["coordinates"][1], v["geometry"]["coordinates"][0])
        for v in nearby_volcano_events
    ]
    nearest_distance = min(distances) if distances else 500.0

    current_level_local = "HIGH" if count else "NONE"

    prior_p_unrest = 0.08
    prior_odds = prior_p_unrest / (1 - prior_p_unrest)

    count_bins = [(1, 0.08, 0.55), (3, 0.25, 0.28), (6, 0.35, 0.12), (None, 0.32, 0.05)]
    mag_bins = [(2, 0.10, 0.45), (3.5, 0.25, 0.30), (5, 0.35, 0.15), (None, 0.30, 0.10)]
    dist_bins = [(50, 0.40, 0.12), (150, 0.30, 0.22), (350, 0.20, 0.33), (None, 0.10, 0.33)]

    p_count_yes, p_count_no = _volcano_bin_likelihoods(count, count_bins)
    p_mag_yes, p_mag_no = _volcano_bin_likelihoods(max_mag, mag_bins)
    p_dist_yes, p_dist_no = _volcano_bin_likelihoods(nearest_distance, dist_bins)

    likelihood_ratio = (
        (p_count_yes / p_count_no)
        * (p_mag_yes / p_mag_no)
        * (p_dist_yes / p_dist_no)
    )
    posterior_odds = prior_odds * likelihood_ratio
    posterior_p = posterior_odds / (1 + posterior_odds)
    probability_pct = posterior_p * 100

    reasons = (
        [f"{count} volcano-linked seismic event(s) detected within 500 km"] if count
        else ["no volcano-linked seismic activity detected within 500 km"]
    )
    if count:
        reasons.append(f"strongest linked event magnitude {round(max_mag, 1)}")
        reasons.append(f"nearest linked event ~{round(nearest_distance, 1)} km away")

    if probability_pct > 65:
        pred_level, window = "HIGH", "unrest likely continuing over the next few days"
    elif probability_pct > 35:
        pred_level, window = "MEDIUM", "possible continued unrest this week"
    elif probability_pct > 12:
        pred_level, window = "LOW", "isolated activity, low continuation likelihood"
    else:
        pred_level, window = "NONE", "no unrest indicated"
        reasons = ["No volcano-linked seismic activity detected nearby"]

    actions = {
        "HIGH": ["Follow official volcanic activity advisories closely", "Avoid areas prone to ashfall or pyroclastic hazards", "Prepare evacuation supplies (masks, goggles)"],
        "MEDIUM": ["Monitor local volcanic activity bulletins"],
        "LOW": ["Stay aware of regional volcanic monitoring updates"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[pred_level]

    confidence = 55 + (10 if all_volcano_events else 0)
    detail_local = hazard_result(pred_level, probability_pct, confidence, reasons, window, actions)
    return current_level_local, detail_local
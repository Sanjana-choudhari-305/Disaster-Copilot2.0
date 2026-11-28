# analysis/engine.py

import requests
import datetime
import concurrent.futures
import logging

from config.settings import (
    OPEN_METEO_FORECAST_URL,
    HAZARD_DISPLAY_NAMES,
    OVERPASS_TOTAL_BUDGET_S,
)
from db.fetch_logs import persist_api_fetch
from utils.geo import get_coordinates
from utils.logger import log_error

logger = logging.getLogger(__name__)

# Import specific predictors from our analysis modules
from analysis.weather import (
    get_global_climatic_zone,
    fetch_historical_rainfall,
    fetch_elevation_profile,
    predict_flood,
    bayesian_flood_prediction,
    predict_landslide,
    predict_storm_cyclone,
    predict_heatwave,
    predict_drought,
    fetch_river_discharge
)
from analysis.seismic import (
    get_earthquakes,
    get_volcano_alerts,
    predict_earthquake_activity,
    bayesian_earthquake_prediction,
    predict_volcano_activity,
    bayesian_volcano_prediction,
)

# These will be created in the next steps (Resources package)
from resources.discovery import fetch_all_live_resources
from resources.estimates import (
    attach_estimated_metrics,
    augment_with_simulated,
    generate_ambulance_data,
)
from resources.routing import dijkstra


def build_early_warning_alerts(hazard_details):
    """hazard_details: dict of {hazard_key: hazard_result}. Returns a
    list of alert dicts for anything at MEDIUM or HIGH, sorted by
    severity (HIGH first)."""
    severity_rank = {"HIGH": 2, "MEDIUM": 1, "LOW": 0, "NONE": -1}
    alerts = []
    for key, detail in hazard_details.items():
        if detail["level"] in ("HIGH", "MEDIUM"):
            alerts.append({
                "hazard": HAZARD_DISPLAY_NAMES.get(key, key.title()),
                "level": detail["level"],
                "probability_pct": detail["probability_pct"],
                "confidence_pct": detail["confidence_pct"],
                "window": detail["expected_window"],
                "reasons": detail["reasons"],
                "actions": detail["actions"],
            })
    alerts.sort(key=lambda a: severity_rank.get(a["level"], -1), reverse=True)
    return alerts


def get_response_hazards(hazard_details):
    """Return hazards that activate emergency response."""
    return {
        key: detail
        for key, detail in hazard_details.items()
        if detail["level"] == "HIGH"
        or (key in ("flood", "earthquake") and detail["level"] == "MEDIUM")
    }


def calculate_composite_risk(hazard_details):
    """Return one score/level derived from the same seven hazard results."""
    level_score_bands = {
        "NONE": (0.0, 14.9), "LOW": (15.0, 39.9),
        "MEDIUM": (40.0, 69.9), "HIGH": (70.0, 99.0),
    }
    hazard_scores = {}
    for hazard_name, detail in hazard_details.items():
        level = detail["level"]
        lower, upper = level_score_bands.get(level, level_score_bands["NONE"])
        evidence_score = detail["probability_pct"] * (
            0.7 + 0.3 * detail["confidence_pct"] / 100
        )
        hazard_scores[hazard_name] = max(lower, min(upper, evidence_score))

    risk_score = max(hazard_scores.values(), default=0.0)
    if risk_score >= 70:
        overall_risk = "HIGH"
    elif risk_score >= 40:
        overall_risk = "MEDIUM"
    else:
        overall_risk = "LOW"

    ranked_hazards = sorted(hazard_scores, key=hazard_scores.get, reverse=True)
    overall_drivers = [
        HAZARD_DISPLAY_NAMES.get(name, name.title())
        for name in ranked_hazards
        if hazard_details[name]["level"] == overall_risk
    ][:3]
    if not overall_drivers:
        overall_drivers = ["No elevated hazards"]

    score_total = sum(hazard_scores.values()) or 1.0
    hazard_weights = {
        name: score / score_total for name, score in hazard_scores.items()
    }
    return overall_risk, risk_score, hazard_scores, overall_drivers, hazard_weights


def _select_dynamic_model(candidates):
    """candidates: list of (model_name, hazard_result) tuples for the
    same hazard. Returns the hazard_result with the highest
    confidence_pct, augmented with a `selected_model` key."""
    best_name, best_detail = max(candidates, key=lambda c: c[1]["confidence_pct"])
    chosen = dict(best_detail)
    chosen["selected_model"] = best_name
    return chosen


def _fetch_open_meteo_forecast(weather_url):
    """Fetch the forecast and persist its outcome without blocking analysis."""
    requested_at = datetime.datetime.now(datetime.timezone.utc)
    completed_at = requested_at
    response = None
    data = {}
    request_error = None
    try:
        response = requests.get(weather_url, timeout=10)
        data = response.json()
    except requests.exceptions.RequestException as exc:
        request_error = f"Request failed: {type(exc).__name__}"
    finally:
        completed_at = datetime.datetime.now(datetime.timezone.utc)

    http_status_code = response.status_code if response is not None else None
    fetch_status = (
        "SUCCESS"
        if response is not None and response.ok and request_error is None
        else "FAILED"
    )
    if request_error is None and fetch_status == "FAILED":
        request_error = f"HTTP request failed with status {http_status_code}"

    try:
        persist_api_fetch(
            source_name="Open-Meteo",
            endpoint_name="forecast",
            requested_at=requested_at,
            completed_at=completed_at,
            status=fetch_status,
            http_status_code=http_status_code,
            records_received=1 if data else 0,
            error_message=request_error,
            raw_response=data if response is not None else None,
        )
    except Exception as exc:
        logger.error(
            "Could not persist Open-Meteo forecast fetch log (%s).",
            type(exc).__name__,
        )

    return data


def run_analysis(place, state=None, country=None):
    lat, lon, district, state, country = get_coordinates(place, state, country)
    if lat is None:
        return None

    zone, disasters = get_global_climatic_zone(lat, lon)

    # ---------- Weather (extended forecast) ----------
    weather_url = (
        f"{OPEN_METEO_FORECAST_URL}?latitude={lat}&longitude={lon}"
        f"&current_weather=true"
        f"&hourly=precipitation,temperature_2m,relative_humidity_2m,surface_pressure"
        f"&daily=precipitation_sum,precipitation_probability_max,temperature_2m_max,"
        f"temperature_2m_min,windspeed_10m_max"
        f"&forecast_days=7&timezone=auto"
    )
    data = _fetch_open_meteo_forecast(weather_url)

    weather = data.get("current_weather", {})
    temperature = weather.get("temperature")
    windspeed = weather.get("windspeed")

    hourly = data.get("hourly", {})
    daily = data.get("daily", {})
    precipitation = hourly.get("precipitation", [])
    temp_series = hourly.get("temperature_2m", [])

    rain_6h = precipitation[:6]
    rain_24h = precipitation[:24] if len(precipitation) >= 24 else precipitation
    temp_24h = temp_series[:24] if len(temp_series) >= 24 else temp_series

    rainfall = max(rain_6h) if rain_6h else 0
    if rainfall == 0 and rain_6h:
        rainfall = sum(rain_6h)
    is_raining = any(r > 0.5 for r in rain_6h)

    # ---------- Best-effort enrichment data (historical + terrain) ----------
    historical, elevation , river_data= None, None, None
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            hist_future = executor.submit(fetch_historical_rainfall, lat, lon)
            elev_future = executor.submit(fetch_elevation_profile, lat, lon)
            river_future = executor.submit(fetch_river_discharge, lat, lon)

            historical = hist_future.result(timeout=6)
            elevation = elev_future.result(timeout=6)
            river_data = river_future.result(timeout=6)
    except concurrent.futures.TimeoutError:
        pass  # keep whichever of historical/elevation already resolved as None

    # ---------- Earthquakes (Model Selection) ----------
    earthquakes = get_earthquakes()
    earthquake_risk, best_eq, earthquake_detail_bayesian = bayesian_earthquake_prediction(earthquakes, lat, lon)
    _, _, earthquake_detail_threshold = predict_earthquake_activity(earthquakes, lat, lon)
    earthquake_detail = _select_dynamic_model([
        ("threshold", earthquake_detail_threshold),
        ("bayesian", earthquake_detail_bayesian),
    ])
    earthquake_prediction = earthquake_detail["level"]

    # ---------- Volcanoes (Model Selection) ----------
    volcanoes = get_volcano_alerts()
    # Filter for nearby volcanoes (within 500km)
    from utils.geo import is_near
    nearby_volcanoes = [
        v for v in volcanoes
        if is_near(lat, lon, v["geometry"]["coordinates"][1], v["geometry"]["coordinates"][0], threshold_km=500)
    ]
    volcano_risk, volcano_detail_bayesian = bayesian_volcano_prediction(nearby_volcanoes, volcanoes, lat, lon)
    _, volcano_detail_threshold = predict_volcano_activity(nearby_volcanoes, volcanoes)
    volcano_detail = _select_dynamic_model([
        ("threshold", volcano_detail_threshold),
        ("bayesian", volcano_detail_bayesian),
    ])
    if any("marapi" in v["properties"]["place"].lower() for v in volcanoes):
        volcano_risk = "HIGH"
    volcano_prediction = volcano_detail["level"]

    # ---------- Flood (Model Selection) ----------
    flood_detail_bayesian = bayesian_flood_prediction(rainfall, windspeed, daily, historical, river_data)
    flood_detail_threshold = predict_flood(rainfall, daily, historical, river_data)
    flood_detail = _select_dynamic_model([
        ("threshold", flood_detail_threshold),
        ("bayesian", flood_detail_bayesian),
    ])
    flood_risk = "NO FLOOD RISK" if flood_detail["level"] == "NONE" else flood_detail["level"]
    flood_prediction = flood_detail["level"] if flood_detail["level"] != "NONE" else "NO RISK"

    # ---------- Remaining Hazards ----------
    landslide_detail = predict_landslide(daily, historical, elevation)
    cyclone_detail = predict_storm_cyclone(weather, hourly, daily)
    heatwave_detail = predict_heatwave(weather, daily, zone)
    drought_detail = predict_drought(daily, historical)

    hazard_details = {
        "flood": flood_detail, "landslide": landslide_detail, "cyclone": cyclone_detail,
        "heatwave": heatwave_detail, "drought": drought_detail,
        "earthquake": earthquake_detail, "volcano": volcano_detail,
    }
    early_warning_alerts = build_early_warning_alerts(hazard_details)

    # ---------- Consistent composite score and overall rating ----------
    (
        overall_risk, risk_score, hazard_scores,
        overall_drivers, adaptive_weights,
    ) = calculate_composite_risk(hazard_details)

    response_hazards = get_response_hazards(hazard_details)
    mas_active = bool(response_hazards)

    # ---------- Emergency response resources ----------
    severity = overall_risk
    hospitals, ambulance_info, food_places, shelters, safe_path, hospital_routes = [], [], [], [], [], []
    police_stations, fire_stations, blood_banks, ambulance_stations = [], [], [], []
    ngos, rescue_teams, community_kitchens = [], [], []
    hospital_error, food_error = None, None

    if mas_active:
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(fetch_all_live_resources, lat, lon)
                live_buckets, live_error = future.result(timeout=OVERPASS_TOTAL_BUDGET_S + 1)
        except concurrent.futures.TimeoutError:
            live_buckets, live_error = {}, "Live resource lookup exceeded the time budget; using simulated data."

        hospital_error = live_error
        food_error = live_error

        hospitals = attach_estimated_metrics(live_buckets.get("hospital", []), "hospital", severity)
        hospitals = augment_with_simulated(hospitals, "hospital", lat, lon, district, severity)
        ambulance_info = generate_ambulance_data(hospitals)

        for h in hospitals[:3]:
            url = f"https://www.google.com/maps/dir/{h['lat']},{h['lon']}/{lat},{lon}"
            hospital_routes.append({"name": h["name"], "url": url})

        danger_weight = 100 if flood_risk == "HIGH" else 20
        graph = {
            "Start": [("SafeZone1", 5), ("DangerZone", danger_weight)],
            "SafeZone1": [("SafeZone2", 5)],
            "DangerZone": [("SafeZone2", danger_weight)],
            "SafeZone2": [],
        }
        safe_path = dijkstra(graph, "Start", "SafeZone2")

        food_places = augment_with_simulated(
            attach_estimated_metrics(live_buckets.get("food", []), "food_distribution_center", severity),
            "food_distribution_center", lat, lon, district, severity,
        )
        shelters = augment_with_simulated(
            attach_estimated_metrics(live_buckets.get("shelter", []), "shelter", severity),
            "shelter", lat, lon, district, severity,
        )
        police_stations = augment_with_simulated(
            attach_estimated_metrics(live_buckets.get("police_station", []), "police_station", severity),
            "police_station", lat, lon, district, severity,
        )
        fire_stations = augment_with_simulated(
            attach_estimated_metrics(live_buckets.get("fire_station", []), "fire_station", severity),
            "fire_station", lat, lon, district, severity,
        )
        blood_banks = augment_with_simulated(
            attach_estimated_metrics(live_buckets.get("blood_bank", []), "blood_bank", severity),
            "blood_bank", lat, lon, district, severity,
        )
        ambulance_stations = augment_with_simulated(
            attach_estimated_metrics(live_buckets.get("ambulance_station", []), "ambulance_station", severity),
            "ambulance_station", lat, lon, district, severity,
        )

        ngos = augment_with_simulated([], "ngo", lat, lon, district, severity)
        rescue_teams = augment_with_simulated([], "rescue_team", lat, lon, district, severity)
        community_kitchens = augment_with_simulated([], "community_kitchen", lat, lon, district, severity)

    safe_lat, safe_lon = lat + 0.05, lon + 0.05
    evacuation_url = (
        f"https://www.google.com/maps/dir/?api=1&origin={lat},{lon}"
        f"&destination={safe_lat},{safe_lon}"
    )

    # ---------- Report text ----------
    now = datetime.datetime.now()
    current_date = now.strftime("%d %B %Y")
    current_time = now.strftime("%I:%M %p")

    report = f"""
    <b>DISASTER ANALYSIS REPORT</b><br/><br/>
    <b>1. Location Details</b><br/>
    Location: {district}, {state}, {country}<br/>
    Date: {current_date}<br/>
    Time: {current_time}<br/><br/>
    <b>2. Weather Information</b><br/>
    Rainfall (6hr): {round(rainfall, 2)} mm<br/>
    Temperature: {temperature} °C<br/>
    Wind Speed: {windspeed} km/h<br/><br/>
    <b>3. Risk Assessment</b><br/>
    Flood Risk: {flood_risk}<br/>
    Earthquake Risk: {earthquake_risk}<br/>
    Volcano Risk: {volcano_risk}<br/><br/>
    <b>4. Predictions</b><br/>
    Flood Prediction: {flood_prediction}<br/>
    Earthquake Prediction: {earthquake_prediction}<br/>
    Volcano Prediction: {volcano_prediction}<br/><br/>
    """

    report += "<b>5. Suggested Action</b><br/>"
    if earthquake_risk == "HIGH":
        report += "High earthquake risk. Move to open safe areas immediately.<br/>"
    elif earthquake_risk == "MEDIUM":
        report += "Moderate earthquake activity. Stay alert and avoid unsafe structures.<br/>"
    elif flood_risk == "HIGH":
        report += "High flood risk. Evacuate low-lying areas.<br/>"
    elif flood_risk == "MEDIUM":
        report += "Moderate flood risk. Stay alert.<br/>"
    elif flood_risk == "LOW":
        report += "Low flood risk. Stay cautious.<br/>"
    else:
        report += "No immediate disaster risk. Safe conditions.<br/>"

    report += "<br/><b>6. Trigger Source</b><br/>"
    if earthquake_risk in ["HIGH", "MEDIUM"]:
        report += "Earthquake Activity"
    elif flood_risk == "HIGH":
        report += "Flood Risk"
    else:
        report += "No Threat"

    if hospitals:
        report += "\n\n🏥 Nearby Hospitals:\n"
        for h in hospitals[:3]:
            distance_note = f" ({h['distance_km']} km)" if h.get("distance_km") is not None else ""
            report += f"- {h['name']}{distance_note}\n"

    return {
        "place_query": place,
        "lat": lat, "lon": lon,
        "district": district, "state": state, "country": country,
        "zone": zone, "disasters": disasters,
        "temperature": temperature, "windspeed": windspeed,
        "rain_6h": rain_6h, "rain_24h": rain_24h, "temp_24h": temp_24h,
        "rainfall": rainfall, "is_raining": is_raining,
        "flood_risk": flood_risk, "flood_prediction": flood_prediction,
        "risk_score": risk_score, "adaptive_weights": adaptive_weights,
        "hazard_scores": hazard_scores, "overall_drivers": overall_drivers,
        "earthquake_risk": earthquake_risk, "earthquake_prediction": earthquake_prediction,
        "best_eq": best_eq,
        "volcano_risk": volcano_risk, "volcano_prediction": volcano_prediction,
        "nearby_volcanoes": nearby_volcanoes,
        "overall_risk": overall_risk, "mas_active": mas_active,
        "response_hazards": response_hazards,
        "flood_detail": flood_detail, "landslide_detail": landslide_detail,
        "cyclone_detail": cyclone_detail, "heatwave_detail": heatwave_detail,
        "drought_detail": drought_detail, "earthquake_detail": earthquake_detail,
        "volcano_detail": volcano_detail, "early_warning_alerts": early_warning_alerts,
        "historical_rainfall": historical, "elevation_profile": elevation,
        "daily_forecast": daily,
        "hospitals": hospitals, "hospital_error": hospital_error,
        "ambulance_info": ambulance_info, "hospital_routes": hospital_routes,
        "food_places": food_places, "food_error": food_error,
        "shelters": shelters,
        "police_stations": police_stations, "fire_stations": fire_stations,
        "blood_banks": blood_banks, "ambulance_stations": ambulance_stations,
        "ngos": ngos, "rescue_teams": rescue_teams, "community_kitchens": community_kitchens,
        "safe_path": safe_path,
        "evacuation_url": evacuation_url,
        "report_text": report,
        "current_date": current_date, "current_time": current_time,
    }
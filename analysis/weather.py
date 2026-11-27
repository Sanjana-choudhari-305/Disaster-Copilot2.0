# analysis/weather.py

import requests
import datetime
import streamlit as st

from config.settings import (
    OPEN_METEO_ARCHIVE_URL,
    OPEN_METEO_ELEVATION_URL
)

def get_global_climatic_zone(lat, lon):
    if abs(lat) >= 66:
        return "Polar Region", ["Extreme Cold", "Blizzards", "Ice Storms"]
    elif 35 <= abs(lat) < 66:
        return "Temperate Region", ["Storms", "Floods", "Wildfires"]
    elif 23 <= abs(lat) < 35:
        return "Subtropical Region", ["Cyclones", "Heatwaves", "Drought"]
    else:
        return "Equatorial Region", ["Heavy Rainfall", "Floods", "Landslides"]

def hazard_result(level, probability_pct, confidence_pct, reasons, window, actions):
    """Shared helper to build a consistent hazard response dictionary."""
    return {
        "level": level,
        "probability_pct": max(0, min(99, round(probability_pct))),
        "confidence_pct": max(30, min(92, round(confidence_pct))),
        "reasons": reasons,
        "expected_window": window,
        "actions": actions,
    }

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_historical_rainfall(lat, lon):
    """Best-effort ~30-day rainfall baseline (soil-saturation proxy) from
    Open-Meteo's archive API. Returns None on any failure — historical
    context is an enrichment, not a dependency; predictions still work
    without it, just with a lower confidence score."""
    try:
        end = datetime.date.today() - datetime.timedelta(days=2)  # archive lags ~2 days
        start = end - datetime.timedelta(days=30)
        url = (
            f"{OPEN_METEO_ARCHIVE_URL}"
            f"?latitude={lat}&longitude={lon}&start_date={start}&end_date={end}"
            "&daily=precipitation_sum&timezone=auto"
        )
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        totals = [v for v in resp.json().get("daily", {}).get("precipitation_sum", []) if v is not None]
        if not totals:
            return None
        return {"total_30d_mm": round(sum(totals), 1)}
    except Exception:
        return None

from config.settings import OPEN_METEO_FLOOD_URL

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_river_discharge(lat, lon):
    """Fetches GloFAS river discharge data to detect riverine flooding."""
    try:
        url = (
            f"{OPEN_METEO_FLOOD_URL}?latitude={lat}&longitude={lon}"
            "&daily=river_discharge&past_days=7&forecast_days=7"
        )
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        discharge = resp.json().get("daily", {}).get("river_discharge", [])
        if not discharge:
            return None
        return {
            "past": discharge[:7],
            "forecast": discharge[7:]
        }
    except Exception:
        return None

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_elevation_profile(lat, lon):
    """Best-effort terrain-gradient proxy for landslide risk: samples
    elevation at the center point plus four ~1.1 km offsets and returns
    the steepest gradient found (m of elevation change per km). Returns
    None on failure."""
    try:
        offset = 0.01  # ~1.1 km at the equator
        lats = [lat, lat + offset, lat - offset, lat, lat]
        lons = [lon, lon, lon, lon + offset, lon - offset]
        url = (
            f"{OPEN_METEO_ELEVATION_URL}"
            f"?latitude={','.join(str(x) for x in lats)}&longitude={','.join(str(x) for x in lons)}"
        )
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        elevations = resp.json().get("elevation", [])
        if len(elevations) < 5 or any(e is None for e in elevations):
            return None
        center = elevations[0]
        max_diff = max(abs(e - center) for e in elevations[1:])
        return {"gradient_m_per_km": round(max_diff / 1.1, 1)}
    except Exception:
        return None

def predict_flood(rain_6h_total, daily, historical, river_data=None):
    daily_precip = [v for v in (daily or {}).get("precipitation_sum", []) if v is not None]
    rain_72h = sum(daily_precip[:3])
    reasons = [f"{round(rain_6h_total, 1)} mm of rain in the last 6 hours"]
    if daily_precip:
        reasons.append(f"{round(rain_72h, 1)} mm forecast over the next 3 days")

    saturation_bonus = 0
    if historical and historical.get("total_30d_mm") is not None:
        total_30d = historical["total_30d_mm"]
        if total_30d > 150:
            saturation_bonus = 10
            reasons.append(f"soil likely saturated ({total_30d} mm fell over the past 30 days)")

    river_bonus = 0
    if river_data and river_data.get("forecast"):
        past_discharge = [v for v in river_data["past"] if v is not None]
        future_discharge = [v for v in river_data["forecast"] if v is not None]
        
        if past_discharge and future_discharge:
            avg_past = sum(past_discharge) / len(past_discharge) if sum(past_discharge) > 0 else 1
            max_future = max(future_discharge)
            
            if max_future > avg_past * 1.5 and max_future > 50:
                river_bonus = 35
                reasons.append(f"River discharge forecast to surge to {round(max_future)} m³/s")
            elif max_future > avg_past * 1.2 and max_future > 50:
                river_bonus = 15
                reasons.append(f"River discharge rising to {round(max_future)} m³/s")
                
            if max_future > 3000:
                river_bonus += 20
                reasons.append("Extreme river volume detected in the local basin")

    score = rain_6h_total * 0.5 + rain_72h * 0.35 + saturation_bonus + river_bonus

    if score > 45:
        level, window = "HIGH", "within 6-24 hours"
    elif score > 22:
        level, window = "MEDIUM", "within 24-48 hours"
    elif score > 8:
        level, window = "LOW", "possible within 3-5 days"
    else:
        level, window = "NONE", "not expected in the near term"
        reasons = ["Rainfall levels are within a normal range"]

    actions = {
        "HIGH": ["Evacuate low-lying areas now", "Move vehicles and valuables to higher ground", "Avoid crossing flooded roads or bridges"],
        "MEDIUM": ["Prepare an evacuation plan", "Monitor local river/drain levels closely", "Avoid unnecessary travel near waterways"],
        "LOW": ["Stay informed via local weather updates", "Clear drains and gutters as a precaution"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[level]

    confidence = 62 + (12 if daily_precip else 0) + (10 if historical else 0)
    return hazard_result(level, score * 1.6, confidence, reasons, window, actions)

def predict_landslide(daily, historical, elevation):
    daily_precip = [v for v in (daily or {}).get("precipitation_sum", []) if v is not None]
    rain_72h = sum(daily_precip[:3])
    gradient = (elevation or {}).get("gradient_m_per_km")

    reasons = []
    if daily_precip:
        reasons.append(f"{round(rain_72h, 1)} mm of rain forecast over the next 3 days")
    if gradient is not None:
        reasons.append(f"local terrain gradient of ~{gradient} m/km near the analyzed point")
    else:
        reasons.append("terrain gradient data unavailable this run")

    terrain_factor = 1.0
    if gradient is not None:
        if gradient > 40:
            terrain_factor = 1.6
        elif gradient > 15:
            terrain_factor = 1.25

    score = rain_72h * terrain_factor * 0.6
    if historical and (historical.get("total_30d_mm") or 0) > 150:
        score *= 1.15
        reasons.append("ground likely already saturated from recent rainfall")

    if score > 55:
        level, window = "HIGH", "within 24-48 hours if rain continues"
    elif score > 28:
        level, window = "MEDIUM", "within 2-4 days if rain continues"
    elif score > 10:
        level, window = "LOW", "low likelihood in the coming week"
    else:
        level, window = "NONE", "not expected in the near term"

    actions = {
        "HIGH": ["Avoid steep slopes and unstable ground immediately", "Watch for cracking soil, tilting trees, or sudden water changes", "Be ready to evacuate on short notice"],
        "MEDIUM": ["Avoid unnecessary travel on hillside roads", "Watch for early warning signs (new cracks, leaning structures)"],
        "LOW": ["Stay aware of local terrain conditions during heavy rain"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[level]

    confidence = 55 + (10 if daily_precip else 0) + (15 if gradient is not None else 0)
    return hazard_result(level, score * 1.3, confidence, reasons, window, actions)

def predict_storm_cyclone(current_weather, hourly, daily):
    pressure_series = [v for v in (hourly or {}).get("surface_pressure", []) if v is not None]
    humidity_series = [v for v in (hourly or {}).get("relative_humidity_2m", []) if v is not None]
    wind_now = (current_weather or {}).get("windspeed", 0) or 0
    daily_wind_max = [v for v in (daily or {}).get("windspeed_10m_max", []) if v is not None]

    reasons = [f"current wind speed {wind_now} km/h"]
    pressure_now = pressure_series[0] if pressure_series else None
    if pressure_now is not None:
        reasons.append(f"surface pressure {round(pressure_now)} hPa")

    score = wind_now * 0.5
    if pressure_now is not None and pressure_now < 1000:
        score += (1000 - pressure_now) * 1.2
        reasons.append("low surface pressure consistent with storm development")
    if humidity_series and (sum(humidity_series[:6]) / len(humidity_series[:6])) > 80:
        score += 8
        reasons.append("sustained high humidity")
    if daily_wind_max:
        forecast_peak = max(daily_wind_max[:3])
        if forecast_peak > wind_now:
            score += (forecast_peak - wind_now) * 0.3
            reasons.append(f"forecast wind gusts up to {round(forecast_peak)} km/h in the next 3 days")

    if score > 75:
        level, window = "HIGH", "within 24-48 hours"
    elif score > 45:
        level, window = "MEDIUM", "within 2-4 days"
    elif score > 25:
        level, window = "LOW", "possible later this week"
    else:
        level, window = "NONE", "not expected in the near term"
        reasons = ["No strong storm signals detected in current conditions or forecast"]

    actions = {
        "HIGH": ["Secure loose outdoor objects and shelter indoors", "Avoid coastal areas and low-lying regions", "Follow official storm/cyclone advisories closely"],
        "MEDIUM": ["Monitor storm advisories", "Prepare emergency supplies and secure property"],
        "LOW": ["Stay aware of forecast updates over the coming days"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[level]

    confidence = 55 + (15 if daily_wind_max else 0) + (10 if pressure_series else 0)
    return hazard_result(level, score * 1.1, confidence, reasons, window, actions)

def predict_heatwave(current_weather, daily, zone):
    daily_max = [v for v in (daily or {}).get("temperature_2m_max", []) if v is not None]
    temp_now = (current_weather or {}).get("temperature")
    threshold = 38 if zone and ("Equatorial" in zone or "Subtropical" in zone) else 35

    reasons = []
    if daily_max:
        reasons.append(f"forecast highs up to {round(max(daily_max[:5]))}\u00b0C over the next 5 days")
    if temp_now is not None:
        reasons.append(f"current temperature {temp_now}\u00b0C")

    hot_days = [t for t in daily_max[:5] if t >= threshold]
    score = len(hot_days) * 20
    if daily_max and max(daily_max[:5]) > threshold + 5:
        score += 20
        reasons.append(f"peak forecast temperature exceeds the {threshold}\u00b0C zone threshold by 5\u00b0C or more")

    if score > 55:
        level, window = "HIGH", "within 1-3 days, lasting multiple days"
    elif score > 25:
        level, window = "MEDIUM", "within 3-5 days"
    elif score > 0:
        level, window = "LOW", "possible later this week"
    else:
        level, window = "NONE", "not expected in the near term"
        reasons = [f"Forecast highs stay below the {threshold}\u00b0C zone threshold"]

    actions = {
        "HIGH": ["Avoid outdoor activity during peak afternoon hours", "Stay hydrated and check on vulnerable individuals", "Watch for heat exhaustion/heatstroke symptoms"],
        "MEDIUM": ["Plan outdoor activities for cooler hours", "Keep extra water and shade available"],
        "LOW": ["Stay aware of the forecast heading into the weekend"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[level]

    confidence = 65 + (15 if daily_max else 0)
    return hazard_result(level, score * 1.2, confidence, reasons, window, actions)

# def predict_drought(daily, historical):
#     daily_precip = [v for v in (daily or {}).get("precipitation_sum", []) if v is not None]
#     rain_7d_forecast = sum(daily_precip[:7])
#     dry_days_forecast = sum(1 for v in daily_precip[:7] if v < 1)

#     reasons = []
#     if daily_precip:
#         reasons.append(f"only {round(rain_7d_forecast, 1)} mm forecast over the next 7 days")
#     if historical and historical.get("total_30d_mm") is not None:
#         reasons.append(f"{historical['total_30d_mm']} mm fell over the past 30 days")

#     # A dry seven-day forecast is a short-term signal, not proof of drought.
#     # Drought escalation requires a dry 30-day baseline as corroboration.
#     forecast_pressure = 0
#     if daily_precip:
#         forecast_pressure += max(0, 10 - rain_7d_forecast) * 3
#         forecast_pressure += dry_days_forecast * 5
#     forecast_pressure = min(100, forecast_pressure)

#     historical_total = historical.get("total_30d_mm") if historical else None
#     if historical_total is None:
#         # Without a baseline, cap the result at LOW regardless of a dry week.
#         score = min(30, forecast_pressure * 0.45)
#         if daily_precip:
#             reasons.append("30-day rainfall baseline unavailable; drought escalation is capped at low")
#     else:
#         rainfall_deficit = max(0, min(100, ((60 - historical_total) / 60) * 100))
#         score = forecast_pressure * 0.35 + rainfall_deficit * 0.65
#         if historical_total < 20:
#             reasons.append("30-day rainfall total is critically below the drought baseline")
#         elif historical_total < 50:
#             reasons.append("30-day rainfall total is below the drought baseline")
#         else:
#             reasons.append("recent 30-day rainfall does not indicate established drought")

#     if historical_total is not None and score >= 70:
#         level, window = "HIGH", "developing over the coming 1-2 weeks"
#     elif historical_total is not None and score >= 45:
#         level, window = "MEDIUM", "developing over the coming 2-4 weeks"
#     elif score >= 15:
#         level, window = "LOW", "early signs only"
#     else:
#         level, window = "NONE", "not indicated at this time"
#         reasons = ["Recent and forecast rainfall are within a normal range"]

#     actions = {
#         "HIGH": ["Implement water conservation measures now", "Prioritize water use for drinking and essential needs", "Coordinate with local agriculture/water authorities"],
#         "MEDIUM": ["Monitor water reserves and reduce non-essential use", "Watch for updated drought advisories"],
#         "LOW": ["Stay aware of rainfall trends over the coming weeks"],
#         "NONE": ["No action needed; continue routine monitoring"],
#     }[level]

#     confidence = 45 + (15 if daily_precip else 0) + (20 if historical_total is not None else 0)
#     return hazard_result(level, score, confidence, reasons, window, actions)

def predict_drought(daily, historical):
    daily_precip = [v for v in (daily or {}).get("precipitation_sum", []) if v is not None]
    rain_7d_forecast = sum(daily_precip[:7]) if daily_precip else 0
    dry_days_forecast = sum(1 for v in daily_precip[:7] if v < 1)

    reasons = []

    # 1. Format forecast statement accurately (don't call 74 mm "only")
    if daily_precip:
        if rain_7d_forecast < 15.0:
            reasons.append(f"only {round(rain_7d_forecast, 1)} mm forecast over the next 7 days")
        else:
            reasons.append(f"{round(rain_7d_forecast, 1)} mm forecast over the next 7 days")

    # 2. Historical baseline context
    historical_total = historical.get("total_30d_mm") if historical else None
    if historical_total is not None:
        reasons.append(f"{historical_total} mm fell over the past 30 days")
        if historical_total < 20:
            reasons.append("30-day rainfall total is critically below the drought baseline")
        elif historical_total < 50:
            reasons.append("30-day rainfall total is below the drought baseline")
        else:
            reasons.append("recent 30-day rainfall does not indicate established drought")

    # 3. Short-term forecast pressure (only builds pressure if incoming forecast is genuinely dry)
    forecast_pressure = 0
    if daily_precip:
        forecast_pressure += max(0, 15 - rain_7d_forecast) * 3
        forecast_pressure += dry_days_forecast * 4
    forecast_pressure = min(100, forecast_pressure)

    # 4. Score calculation
    if historical_total is None:
        score = min(30, forecast_pressure * 0.45)
        if daily_precip:
            reasons.append("30-day rainfall baseline unavailable; drought escalation is capped at low")
    else:
        rainfall_deficit = max(0, min(100, ((60 - historical_total) / 60) * 100))
        score = forecast_pressure * 0.35 + rainfall_deficit * 0.65

    # -------------------------------------------------------------
    # MUTUAL EXCLUSION / SUPPRESSION OVERRIDE
    # If substantial rain is arriving (>= 25 mm in 7 days), drought cannot develop
    # -------------------------------------------------------------
    if rain_7d_forecast >= 25.0:
        score = min(score, 10.0)  # Crush probability to negligible
        reasons.append("drought risk suppressed due to incoming heavy precipitation")

    # Determine risk level and time window
    if historical_total is not None and score >= 70:
        level, window = "HIGH", "developing over the coming 1-2 weeks"
    elif historical_total is not None and score >= 45:
        level, window = "MEDIUM", "developing over the coming 2-4 weeks"
    elif score >= 15:
        level, window = "LOW", "early signs only"
    else:
        level, window = "NONE", "not expected in the near term"
        if not reasons:
            reasons = ["Recent and forecast rainfall are within a normal range"]

    actions = {
        "HIGH": ["Implement water conservation measures now", "Prioritize water use for drinking and essential needs", "Coordinate with local agriculture/water authorities"],
        "MEDIUM": ["Monitor water reserves and reduce non-essential use", "Watch for updated drought advisories"],
        "LOW": ["Stay aware of rainfall trends over the coming weeks"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[level]

    confidence = 45 + (15 if daily_precip else 0) + (20 if historical_total is not None else 0)
    return hazard_result(level, score, confidence, reasons, window, actions)

def _bin_likelihoods(value, bins):
    """bins: list of (upper_bound, p_given_flood, p_given_no_flood).
    The last entry's upper_bound may be None for 'no upper limit'."""
    for upper, p_flood, p_no_flood in bins:
        if upper is None or value < upper:
            return p_flood, p_no_flood
    return bins[-1][1], bins[-1][2]

def bayesian_flood_prediction(rain_6h_total, wind_speed, daily_data, hist_data, river_data = None):
    daily_precip = [v for v in (daily_data or {}).get("precipitation_sum", []) if v is not None]
    rain_72h = sum(daily_precip[:3])
    wind_speed = wind_speed or 0

    prior_p_flood = 0.10  # base rate before observing any evidence
    prior_odds = prior_p_flood / (1 - prior_p_flood)

    rain_6h_bins = [(5, 0.05, 0.55), (15, 0.20, 0.30), (30, 0.45, 0.10), (None, 0.30, 0.05)]
    wind_bins = [(20, 0.15, 0.45), (40, 0.30, 0.35), (60, 0.35, 0.15), (None, 0.20, 0.05)]
    rain_72h_bins = [(20, 0.10, 0.50), (50, 0.25, 0.30), (100, 0.35, 0.15), (None, 0.30, 0.05)]

    p_r6h_flood, p_r6h_noflood = _bin_likelihoods(rain_6h_total, rain_6h_bins)
    p_wind_flood, p_wind_noflood = _bin_likelihoods(wind_speed, wind_bins)
    p_r72h_flood, p_r72h_noflood = _bin_likelihoods(rain_72h, rain_72h_bins)

    likelihood_ratio = (
        (p_r6h_flood / p_r6h_noflood)
        * (p_wind_flood / p_wind_noflood)
        * (p_r72h_flood / p_r72h_noflood)
    )
    posterior_odds = prior_odds * likelihood_ratio
    posterior_p = posterior_odds / (1 + posterior_odds)

    saturation_note = None
    if hist_data and hist_data.get("total_30d_mm") is not None:
        total_30d = hist_data["total_30d_mm"]
        if total_30d > 150:
            posterior_odds *= 1.6
            posterior_p = posterior_odds / (1 + posterior_odds)
            saturation_note = f"soil likely saturated ({total_30d} mm fell over the past 30 days)"

        probability_pct = posterior_p * 100

    reasons = [
        f"{round(rain_6h_total, 1)} mm of rain in the last 6 hours",
        f"wind speed {round(wind_speed, 1)} km/h",
    ]
    if daily_precip:
        reasons.append(f"{round(rain_72h, 1)} mm forecast over the next 3 days")
    if saturation_note:
        reasons.append(saturation_note)

    if river_data and river_data.get("forecast"):
        past_discharge = [v for v in river_data["past"] if v is not None]
        future_discharge = [v for v in river_data["forecast"] if v is not None]
        
        if past_discharge and future_discharge:
            avg_past = sum(past_discharge) / len(past_discharge) if sum(past_discharge) > 0 else 1
            max_future = max(future_discharge)
            
            if max_future > avg_past * 1.5 and max_future > 50:
                posterior_odds *= 3.0
                reasons.append(f"River discharge forecast to surge to {round(max_future)} m³/s")
            elif max_future > avg_past * 1.2 and max_future > 50:
                posterior_odds *= 1.5
                reasons.append(f"River discharge rising to {round(max_future)} m³/s")
                
            if max_future > 3000:
                posterior_odds *= 1.5
                reasons.append("Extreme river volume detected in the local basin")

    probability_pct = (posterior_odds / (1 + posterior_odds)) * 100

    if probability_pct > 70:
        level, window = "HIGH", "within 6-24 hours"
    elif probability_pct > 40:
        level, window = "MEDIUM", "within 24-48 hours"
    elif probability_pct > 15:
        level, window = "LOW", "possible within 3-5 days"
    else:
        level, window = "NONE", "not expected in the near term"
        reasons = ["Rainfall and wind levels are within a normal range"]

    actions = {
        "HIGH": ["Evacuate low-lying areas now", "Move vehicles and valuables to higher ground", "Avoid crossing flooded roads or bridges"],
        "MEDIUM": ["Prepare an evacuation plan", "Monitor local river/drain levels closely", "Avoid unnecessary travel near waterways"],
        "LOW": ["Stay informed via local weather updates", "Clear drains and gutters as a precaution"],
        "NONE": ["No action needed; continue routine monitoring"],
    }[level]

    confidence = 62 + (12 if daily_precip else 0) + (10 if hist_data else 0)
    return hazard_result(level, probability_pct, confidence, reasons, window, actions)
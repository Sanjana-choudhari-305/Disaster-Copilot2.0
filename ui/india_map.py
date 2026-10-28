"""Localized map view for India-specific risk predictions."""

from html import escape
import math

import requests
import streamlit as st

from analysis.engine import (
    _select_dynamic_model,
    calculate_composite_risk,
    run_analysis,
)
from analysis.seismic import (
    bayesian_earthquake_prediction,
    bayesian_volcano_prediction,
    get_cached_global_danger_feed,
    get_earthquakes,
    get_volcano_alerts,
    predict_earthquake_activity,
    predict_volcano_activity,
)
from analysis.weather import (
    bayesian_flood_prediction,
    get_global_climatic_zone,
    predict_drought,
    predict_flood,
    predict_heatwave,
    predict_landslide,
    predict_storm_cyclone,
)
from config.settings import INDIA_RISK_SCAN_LOCATIONS, OPEN_METEO_FORECAST_URL
from utils.geo import is_near
from utils.logger import log_error


INDIA_DEFAULT_CENTER = (22.5937, 78.9629)
INDIA_BOUNDS = ((5.0, 65.0), (38.0, 100.0))
INDIA_COORDINATE_BOUNDS = ((6.0, 68.0), (37.5, 98.0))
HAZARD_LABELS = {
    "flood": "Flood",
    "landslide": "Landslide",
    "cyclone": "Cyclone",
    "heatwave": "Heatwave",
    "drought": "Drought",
    "earthquake": "Earthquake",
    "volcano": "Volcano",
}
INDIA_SCAN_TTL_SECONDS = 1800
INDIA_SCAN_RADIUS_METERS = 25000
SCAN_HAZARD_WEIGHTS = {
    "flood": 1.2,
    "landslide": 1.1,
    "cyclone": 1.2,
    "heatwave": 1.0,
    "drought": 0.7,
    "earthquake": 1.1,
    "volcano": 0.8,
}

__all__ = ["render_india_hazard_map", "upsert_india_prediction"]


@st.cache_data(ttl=INDIA_SCAN_TTL_SECONDS, show_spinner=False)
def get_india_risk_scan():
    """Score representative Indian locations from one shared forecast request."""
    coordinates = INDIA_RISK_SCAN_LOCATIONS
    params = {
        "latitude": ",".join(str(item["lat"]) for item in coordinates),
        "longitude": ",".join(str(item["lon"]) for item in coordinates),
        "current_weather": "true",
        "hourly": "precipitation,temperature_2m,relative_humidity_2m,surface_pressure",
        "daily": (
            "precipitation_sum,precipitation_probability_max,temperature_2m_max,"
            "temperature_2m_min,windspeed_10m_max"
        ),
        "forecast_days": 7,
        "timezone": "Asia/Kolkata",
    }

    try:
        response = requests.get(OPEN_METEO_FORECAST_URL, params=params, timeout=20)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        log_error("India risk scan forecast request failed.", exc=exc)
        return [], "Current forecast data is unavailable; the India risk scan could not run."

    forecasts = payload if isinstance(payload, list) else [payload]
    if len(forecasts) != len(coordinates):
        log_error(
            "India risk scan received an unexpected number of forecast locations.",
            exc=ValueError(f"Expected {len(coordinates)} forecasts; received {len(forecasts)}."),
        )
        return [], "Forecast data did not include all monitoring locations; the scan was not shown."

    seismic_note = None
    try:
        earthquakes = get_earthquakes()
    except Exception as exc:
        earthquakes = []
        seismic_note = "Recent earthquake feed unavailable; seismic risk is omitted from this scan."
        log_error("India risk scan earthquake feed failed.", exc=exc)
    volcanoes = get_volcano_alerts()
    results = []
    try:
        for location, forecast in zip(coordinates, forecasts):
            results.append(_score_scan_location(location, forecast, earthquakes, volcanoes))
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        log_error("India risk scan could not score a monitoring location.", exc=exc)
        return [], "Some forecast data was malformed; the India risk scan could not be completed."

    results.sort(key=lambda result: result["risk_score"], reverse=True)
    notes = [seismic_note] if seismic_note else []
    return results, " ".join(notes) or None


def _score_scan_location(location, forecast, earthquakes, volcanoes):
    """Apply the existing hazard scorers to one monitoring-point forecast."""
    weather = forecast.get("current_weather") or {}
    hourly = forecast.get("hourly") or {}
    daily = forecast.get("daily") or {}
    precipitation = [
        value for value in (hourly.get("precipitation") or [])[:6]
        if value is not None
    ]
    rain_6h = max(precipitation, default=0)
    if rain_6h == 0 and precipitation:
        rain_6h = sum(precipitation)
    zone, _ = get_global_climatic_zone(location["lat"], location["lon"])

    flood_candidates = [
        ("threshold", predict_flood(rain_6h, daily, None)),
        ("bayesian", bayesian_flood_prediction(
            rain_6h, weather.get("windspeed", 0), daily, None
        )),
    ]
    flood_detail = _select_dynamic_model(flood_candidates)
    earthquake_candidates = [
        ("threshold", predict_earthquake_activity(
            earthquakes, location["lat"], location["lon"]
        )[2]),
        ("bayesian", bayesian_earthquake_prediction(
            earthquakes, location["lat"], location["lon"]
        )[2]),
    ]
    earthquake_detail = _select_dynamic_model(earthquake_candidates)
    nearby_volcanoes = [
        event for event in volcanoes
        if is_near(
            location["lat"],
            location["lon"],
            event["geometry"]["coordinates"][1],
            event["geometry"]["coordinates"][0],
            threshold_km=500,
        )
    ]
    volcano_detail = _select_dynamic_model([
        ("threshold", predict_volcano_activity(nearby_volcanoes, volcanoes)[1]),
        ("bayesian", bayesian_volcano_prediction(
            nearby_volcanoes, volcanoes, location["lat"], location["lon"]
        )[1]),
    ])
    hazard_details = {
        "flood": flood_detail,
        "landslide": predict_landslide(daily, None, None),
        "cyclone": predict_storm_cyclone(weather, hourly, daily),
        "heatwave": predict_heatwave(weather, daily, zone),
        "drought": predict_drought(daily, None),
        "earthquake": earthquake_detail,
        "volcano": volcano_detail,
    }
    _, _, _, drivers, _ = calculate_composite_risk(hazard_details)
    overall_risk, risk_score, hazard_scores = _calibrate_scan_risk(hazard_details)
    name = f"{location['district']}, {location['state']}"
    return {
        "lat": location["lat"],
        "lon": location["lon"],
        "location_name": name,
        "district": location["district"],
        "state": location["state"],
        "overall_risk": overall_risk,
        "risk_score": risk_score,
        "hazard_scores": hazard_scores,
        "overall_drivers": drivers,
        "hazards": {
            key: {
                "probability_pct": detail["probability_pct"],
                "actions": detail["actions"],
            }
            for key, detail in hazard_details.items()
        },
        "radius": INDIA_SCAN_RADIUS_METERS,
    }


def _calibrate_scan_risk(hazard_details):
    """Conservatively score the national scan using weighted evidence and corroboration."""
    evidence_scores = {}
    for hazard, detail in hazard_details.items():
        probability = detail.get("probability_pct", 0)
        confidence = detail.get("confidence_pct", 0)
        try:
            evidence_scores[hazard] = float(probability) * (
                0.7 + 0.3 * float(confidence) / 100
            )
        except (TypeError, ValueError):
            evidence_scores[hazard] = 0.0
        if not math.isfinite(evidence_scores[hazard]):
            evidence_scores[hazard] = 0.0

    weight_total = sum(SCAN_HAZARD_WEIGHTS.get(hazard, 1.0) for hazard in evidence_scores)
    weighted_baseline = sum(
        score * SCAN_HAZARD_WEIGHTS.get(hazard, 1.0)
        for hazard, score in evidence_scores.items()
    ) / weight_total if weight_total else 0.0
    strongest_evidence = max(evidence_scores.values(), default=0.0)
    scan_score = 0.75 * strongest_evidence + 0.25 * weighted_baseline

    severe_confirmed = any(
        detail.get("level") == "HIGH"
        and evidence_scores.get(hazard, 0.0) >= 70
        for hazard, detail in hazard_details.items()
    )
    notable_warnings = sum(
        detail.get("level") in {"MEDIUM", "HIGH"}
        and evidence_scores.get(hazard, 0.0) >= 40
        for hazard, detail in hazard_details.items()
    )

    if scan_score >= 70 and severe_confirmed:
        return "HIGH", scan_score, evidence_scores
    if scan_score >= 40 and notable_warnings:
        return "MEDIUM", min(scan_score, 69.9), evidence_scores
    return "LOW", min(scan_score, 39.9), evidence_scores


def _severity_style(risk_score):
    """Return the map colors for the application's composite-score bands."""
    if risk_score >= 70:
        return "#D32F2F", "red"
    if risk_score >= 40:
        return "#FFA000", "orange"
    return "#388E3C", "green"


def _india_prediction_record(analysis):
    """Reduce an analysis result to the fields needed by the regional map."""
    if str(analysis.get("country", "")).strip().casefold() != "india":
        return None

    try:
        lat = float(analysis["lat"])
        lon = float(analysis["lon"])
        risk_score = float(analysis["risk_score"])
    except (KeyError, TypeError, ValueError):
        return None

    if not all(math.isfinite(value) for value in (lat, lon, risk_score)):
        return None
    (south, west), (north, east) = INDIA_COORDINATE_BOUNDS
    if not (south <= lat <= north and west <= lon <= east):
        return None

    district = str(analysis.get("district") or analysis.get("location_name") or "India")
    state = str(analysis.get("state") or "")
    location_name = ", ".join(part for part in (district, state) if part)
    record = {
        "lat": lat,
        "lon": lon,
        "location_name": location_name,
        "overall_risk": str(analysis.get("overall_risk") or "LOW").upper(),
        "risk_score": risk_score,
        "hazard_scores": dict(analysis.get("hazard_scores") or {}),
        "hazards": {},
    }

    for hazard in HAZARD_LABELS:
        detail = analysis.get(f"{hazard}_detail")
        if isinstance(detail, dict):
            record["hazards"][hazard] = {
                "probability_pct": detail.get("probability_pct", 0),
                "actions": detail.get("actions", []),
            }
    return record


def upsert_india_prediction(active_predictions, analysis):
    """Append an India analysis or replace the existing entry for that place."""
    predictions = list(active_predictions or [])
    record = _india_prediction_record(analysis)
    if record is None:
        return predictions

    key = record["location_name"].casefold()
    for index, prediction in enumerate(predictions):
        if str(prediction.get("location_name", "")).casefold() == key:
            previous_revision = prediction.get("revision", 0)
            record["revision"] = (
                previous_revision + 1 if isinstance(previous_revision, int) else 1
            )
            predictions.pop(index)
            predictions.append(record)
            break
    else:
        record["revision"] = 1
        predictions.append(record)
    return predictions


def _popup_html(prediction):
    location_name = escape(str(prediction["location_name"]))
    risk = escape(str(prediction["overall_risk"]))
    risk_score = prediction["risk_score"]
    color, _ = _severity_style(risk_score)

    scores = prediction.get("hazard_scores") or {}
    ordered_hazards = sorted(
        (key for key in prediction.get("hazards", {}) if key in HAZARD_LABELS),
        key=lambda key: scores.get(key, 0),
        reverse=True,
    )[:3]
    badges = []
    for hazard in ordered_hazards:
        detail = prediction["hazards"][hazard]
        try:
            probability = float(detail.get("probability_pct", 0))
        except (TypeError, ValueError):
            probability = 0
        if not math.isfinite(probability):
            probability = 0
        badges.append(
            "<span style='display:inline-block;margin:3px 4px 3px 0;padding:4px 7px;"
            "border-radius:12px;background:#eef2f7;color:#263238;font-size:12px'>"
            f"{escape(HAZARD_LABELS[hazard])}: {probability:.0f}%</span>"
        )

    advisory = "Monitor official local alerts and follow instructions from emergency services."
    for hazard in ordered_hazards:
        actions = prediction["hazards"][hazard].get("actions") or []
        if actions:
            advisory = str(actions[0])
            break

    return (
        "<div style='min-width:230px;font-family:Arial,sans-serif'>"
        f"<strong style='font-size:15px'>{location_name}</strong>"
        f"<div style='margin:6px 0;color:{color};font-weight:700'>"
        f"{risk} · {risk_score:.1f}</div>"
        f"<div>{''.join(badges) or 'No hazard details available'}</div>"
        "<div style='margin-top:8px;font-size:12px'><strong>Advisory:</strong> "
        f"{escape(advisory)}</div></div>"
    )


def _search_feature(location):
    popup = _popup_html(location)
    return {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [location["lon"], location["lat"]],
        },
        "properties": {
            "name": location["location_name"],
            "overall_risk": location["overall_risk"],
            "risk_score": f"{location['risk_score']:.1f}",
            "color": _severity_style(location["risk_score"])[0],
            "popup_html": popup,
        },
    }


def _india_live_alerts(events):
    """Keep elevated GDACS alerts with usable coordinates inside India bounds."""
    (south, west), (north, east) = INDIA_COORDINATE_BOUNDS
    india_alerts = []
    for event in events or []:
        if str(event.get("country", "")).strip().casefold() != "india":
            continue
        if event.get("alert_level") not in ("Red", "Orange"):
            continue
        try:
            lat, lon = float(event["lat"]), float(event["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not all(math.isfinite(value) for value in (lat, lon)):
            continue
        if south <= lat <= north and west <= lon <= east:
            india_alerts.append({**event, "lat": lat, "lon": lon})
    return india_alerts


def _alert_popup_html(alert):
    color = "#D32F2F" if alert["alert_level"] == "Red" else "#FFA000"
    return (
        "<div style='min-width:220px;font-family:Arial,sans-serif'>"
        f"<strong>{escape(str(alert.get('title') or alert.get('hazard') or 'India alert'))}</strong>"
        f"<div style='margin:5px 0;color:{color};font-weight:700'>"
        f"{escape(str(alert['alert_level']))} · "
        f"{escape(str(alert.get('hazard') or 'Hazard'))}</div>"
        f"<div>{escape(str(alert.get('country') or 'India'))}</div>"
        f"<div style='margin-top:5px;font-size:12px'>"
        f"{escape(str(alert.get('description') or 'Active GDACS alert'))}</div>"
        "</div>"
    )


def _analyze_searched_place(place):
    """Run the standard local analysis for a place entered on the India map."""
    query = place.strip()
    if not query:
        st.warning("Enter an Indian city, town, or district to analyze.")
        return

    location_parts = [part.strip() for part in query.split(",") if part.strip()]
    district = location_parts[0]
    state = location_parts[1] if len(location_parts) > 1 else None
    try:
        with st.spinner(f"Analyzing {district}..."):
            result = run_analysis(district, state=state, country="India")
    except Exception as exc:
        log_error("India map location analysis failed.", exc=exc)
        st.error("The location could not be analyzed. Please try another place.")
        return

    if result is None:
        st.error(
            "The place could not be located in India. Check the spelling and try a city, "
            "town, or district name."
        )
        return

    record = _india_prediction_record(result)
    if record is None:
        st.error(
            "The location resolved outside the supported India map area. "
            "Please refine the place name and try again."
        )
        return

    st.session_state.analysis = result
    st.session_state["india_hazard_predictions"] = upsert_india_prediction(
        st.session_state.get("india_hazard_predictions", []), result
    )
    st.success(
        f"Analysis complete for {record['location_name']}: "
        f"{record['overall_risk']} · {record['risk_score']:.1f}"
    )


def render_india_hazard_map(active_predictions):
    """Render scanned India risk zones, live alerts, and a place search."""
    try:
        import folium
        from folium.plugins import Search
        from folium import Element
        from streamlit_folium import st_folium
    except ImportError as exc:
        log_error("India regional map dependencies are unavailable.", exc=exc)
        st.error(
            "The India Regional Hazard Map requires `folium` and `streamlit-folium`. "
            "Install them with `python -m pip install folium streamlit-folium`."
        )
        return

    st.markdown("### 🇮🇳 India Risk Zones")
    st.caption(
        "Colored circles show current model-scored forecast signals at representative "
        "Indian locations. Red/orange GDACS alerts are shown separately when available."
    )
    with st.form("india_hazard_place_search"):
        place_query = st.text_input(
            "Search an Indian city, town, or district",
            placeholder="For example: Kirandul, Chhattisgarh",
            key="india_hazard_place_query",
        )
        submitted = st.form_submit_button("🔎 Analyze this place", type="primary")
    if submitted:
        _analyze_searched_place(place_query)

    refresh_scan = st.button("↻ Refresh India-wide risk scan")
    if refresh_scan:
        get_india_risk_scan.clear()
    with st.spinner("Checking current forecast and hazard signals across India..."):
        scan_results, scan_error = get_india_risk_scan()
    elevated_scan_results = [
        result for result in scan_results if result["risk_score"] >= 40
    ]
    st.caption(
        f"Forecast scan: {len(scan_results)} representative locations · "
        f"{len(elevated_scan_results)} currently score MEDIUM or HIGH · "
        f"refreshes every 30 minutes."
    )
    st.markdown(
        "<span style='color:#D32F2F;font-weight:700'>● HIGH (70+; severe signal)</span> &nbsp; "
        "<span style='color:#FFA000;font-weight:700'>● MEDIUM (40–69.9; notable evidence)</span> &nbsp; "
        "<span style='color:#388E3C;font-weight:700'>● LOW (&lt;40; baseline / limited evidence)</span>",
        unsafe_allow_html=True,
    )
    if scan_error:
        st.warning(scan_error)

    if elevated_scan_results:
        with st.form("india_risk_zone_prediction"):
            selected_risk_zone = st.selectbox(
                "Choose a marked MEDIUM/HIGH location to run its full prediction",
                elevated_scan_results,
                format_func=lambda item: (
                    f"{item['location_name']} — {item['overall_risk']} · "
                    f"{item['risk_score']:.1f}"
                ),
                key="india_risk_zone_selection",
            )
            analyze_zone = st.form_submit_button(
                "Analyze selected risk zone", type="primary"
            )
        if analyze_zone:
            _analyze_searched_place(
                f"{selected_risk_zone['district']}, {selected_risk_zone['state']}"
            )
    elif not scan_error:
        st.info(
            "The latest scan found no monitored location scoring MEDIUM or HIGH. "
            "Try a manual place search or refresh later; this is a representative scan, "
            "not a guarantee that every locality is risk-free."
        )

    predictions = [
        prediction for prediction in (
            st.session_state.get("india_hazard_predictions", active_predictions) or []
        )
        if isinstance(prediction, dict)
        and all(key in prediction for key in ("lat", "lon", "risk_score", "location_name"))
    ]
    all_alerts, feed_error = get_cached_global_danger_feed()
    alerts = _india_live_alerts(all_alerts)
    latest = predictions[-1] if predictions else None
    focus = latest
    center = [focus["lat"], focus["lon"]] if focus else list(INDIA_DEFAULT_CENTER)
    zoom = 8 if latest else 5

    india_map = folium.Map(
        location=center,
        zoom_start=zoom,
        min_zoom=4,
        max_zoom=12,
        tiles="OpenStreetMap",
        control_scale=True,
    )
    (south, west), (north, east) = INDIA_BOUNDS
    india_map.get_root().script.add_child(
        Element(
            f"{india_map.get_name()}.setMaxBounds("
            f"new L.LatLngBounds(new L.LatLng({south}, {west}), "
            f"new L.LatLng({north}, {east})));"
            f"{india_map.get_name()}.options.maxBoundsViscosity = 1.0;"
        )
    )

    monitored_locations = list(scan_results)
    monitored_locations.extend(
        prediction for prediction in predictions
        if prediction.get("location_name") not in {
            location.get("location_name") for location in monitored_locations
        }
    )
    search_layer = folium.GeoJson(
        {
            "type": "FeatureCollection",
            "features": [_search_feature(location) for location in monitored_locations],
        },
        name="Search monitored locations",
        style_function=lambda feature: {
            "color": feature["properties"]["color"],
            "fillColor": feature["properties"]["color"],
            "fillOpacity": 0.75,
            "weight": 2,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["name", "overall_risk", "risk_score"],
            aliases=["Location", "Risk", "Score"],
        ),
        popup=folium.GeoJsonPopup(
            fields=["popup_html"],
            aliases=[""],
            labels=False,
            parse_html=True,
        ),
    ).add_to(india_map)
    Search(
        layer=search_layer,
        search_label="name",
        search_zoom=8,
        placeholder="Search monitored district",
        collapsed=False,
        position="topleft",
    ).add_to(india_map)

    for location in scan_results:
        lat, lon = location["lat"], location["lon"]
        score = location["risk_score"]
        color, icon_color = _severity_style(score)
        folium.Circle(
            location=[lat, lon],
            radius=location["radius"],
            color=color,
            weight=2 if score >= 40 else 1,
            fill=True,
            fill_color=color,
            fill_opacity=0.28 if score >= 70 else (0.2 if score >= 40 else 0.08),
            tooltip=(
                f"{location['location_name']} · {location['overall_risk']} · "
                f"{score:.1f}"
            ),
        ).add_to(india_map)
        folium.Marker(
            location=[lat, lon],
            tooltip=f"{location['location_name']} · {score:.1f}",
            popup=folium.Popup(_popup_html(location), max_width=360),
            icon=folium.Icon(
                color=icon_color,
                icon="exclamation-sign" if score >= 40 else "info-sign",
                prefix="glyphicon",
            ),
        ).add_to(india_map)
        label = escape(str(location["district"]))
        folium.Marker(
            location=[lat, lon],
            icon=folium.DivIcon(
                icon_size=(0, 0),
                icon_anchor=(0, 0),
                html=(
                    "<div style='transform:translate(10px,-18px);white-space:nowrap;"
                    "background:rgba(255,255,255,.92);border:1px solid #64748b;"
                    "border-radius:4px;padding:2px 5px;color:#172033;font-size:11px;"
                    "font-weight:700;box-shadow:0 1px 3px #64748b'>"
                    f"{label}</div>"
                ),
            ),
        ).add_to(india_map)

    for prediction in predictions:
        lat, lon = prediction["lat"], prediction["lon"]
        score = prediction["risk_score"]
        color, icon_color = _severity_style(score)
        folium.Circle(
            location=[lat, lon],
            radius=20000,
            color=color,
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.2,
            tooltip=f"{prediction['location_name']} · {score:.1f}",
        ).add_to(india_map)
        folium.Marker(
            location=[lat, lon],
            tooltip=f"{prediction['location_name']} · {score:.1f}",
            popup=folium.Popup(_popup_html(prediction), max_width=360),
            icon=folium.Icon(
                color=icon_color,
                icon="exclamation-sign",
                prefix="glyphicon",
            ),
        ).add_to(india_map)

    for alert in alerts:
        lat, lon = alert["lat"], alert["lon"]
        color = "#D32F2F" if alert["alert_level"] == "Red" else "#FFA000"
        radius = alert.get("radius", 20000)
        try:
            radius = float(radius)
        except (TypeError, ValueError):
            radius = 20000
        if not math.isfinite(radius) or radius <= 0:
            radius = 20000
        folium.Circle(
            location=[lat, lon],
            radius=radius,
            color=color,
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.16,
            tooltip=f"{alert.get('alert_level')} GDACS alert · {alert.get('hazard')}",
        ).add_to(india_map)
        folium.Marker(
            location=[lat, lon],
            tooltip=f"{alert.get('alert_level')} · {alert.get('title') or alert.get('hazard')}",
            popup=folium.Popup(_alert_popup_html(alert), max_width=360),
            icon=folium.Icon(
                color="red" if alert["alert_level"] == "Red" else "orange",
                icon="warning-sign",
                prefix="glyphicon",
            ),
        ).add_to(india_map)

    scan_revision = sum(round(item["risk_score"] * 10) for item in scan_results)
    latest_key = (
        f"{latest['lat']:.4f}_{latest['lon']:.4f}_{latest['risk_score']:.1f}"
        f"_{latest.get('revision', 1)}"
        if latest else "default"
    )
    st_folium(
        india_map,
        width=None,
        height=620,
        key=f"india_hazard_map_{latest_key}_{len(predictions)}_{scan_revision}",
        returned_objects=[],
    )
    if feed_error:
        st.warning(f"{feed_error} Live GDACS risk zones could not be loaded.")
    elif not alerts:
        st.caption("No elevated active GDACS alerts are currently listed for India.")
    st.caption(
        "Forecast scan points are representative city/district locations, not complete "
        "district coverage. Their 25 km circles are visualization buffers, not validated "
        "hazard footprints. GDACS circles show alert coverage approximations. Follow official "
        "local warnings for decisions."
    )

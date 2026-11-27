# ui/tabs.py

import os
import hashlib
import datetime
from html import escape
import streamlit as st
import pandas as pd
import pydeck as pdk
import matplotlib.pyplot as plt

# --- Internal Imports (Based on proposed package structure) ---
from config import (
    _HOME_CSS, _PREDICTION_CSS, _RESPONSE_CSS, _ANALYTICS_CSS, _REPORT_CSS,
    AUDIO_LANGUAGES, VOICE_INPUT_LANGUAGES, CONTINENTS
)
from config.settings import HAZARD_DISPLAY_NAMES

# You will define these in ui/components.py
from ui.components import (
    _render_hazard_card, _render_quick_stats, _render_route_section,
    _render_resource_group, _render_ambulance_section, _resource_display_name
)

# You will define these in analysis/seismic.py and analysis/engine.py
# from analysis.seismic import get_cached_global_danger_feed, get_earthquakes
# from analysis.engine import run_analysis, get_country_risk_scores, _risk_gradient_color
# Import from seismic and engine correctly
from analysis.seismic import (
    get_cached_global_danger_feed, 
    get_earthquakes,
    get_country_risk_scores, 
    _risk_gradient_color
)
from analysis.engine import run_analysis

# You will define these in utils/geo.py (or similar API wrapper)
from utils.geo import (
    load_world_map, get_countries_by_continent, 
    get_states_for_country, get_districts_for_state
)

# You will define these in outputs/pdf_report.py and outputs/voice.py
from outputs.pdf_report import create_pdf, _build_location_map_png
from outputs.voice import (
    build_audio_narrative, _sanitize_for_speech, generate_audio_report,
    transcribe_location_audio, resolve_spoken_location
)
from utils.logger import log_error
from ui.india_map import upsert_india_prediction


# =========================================================
#  RENDER: HOME / GLOBAL RISK TAB
# =========================================================
def render_danger_locations_tab():
    st.markdown(_HOME_CSS, unsafe_allow_html=True)
    all_global_events, danger_feed_error = get_cached_global_danger_feed()
    elevated_events = [
        event for event in all_global_events
        if event["alert_level"] in ("Red", "Orange")
    ]
    displayed_events = (elevated_events or all_global_events)[:12]

    st.markdown("### 🚨 Global Danger Locations")
    st.caption("Flood, earthquake, and volcano alerts from GDACS · refreshed every five minutes")
    if danger_feed_error:
        st.warning(danger_feed_error)
        return
    if not displayed_events:
        st.success("No active flood, earthquake, or volcano alerts are currently listed by GDACS.")
        return

    if elevated_events:
        st.warning(
            f"{len(elevated_events)} orange/red location alert(s) currently require attention. "
            "Run a local analysis before making location-specific decisions."
        )
    else:
        st.info("No orange/red alerts are active. Showing monitored green advisories.")

    for start in range(0, len(displayed_events), 3):
        columns = st.columns(3)
        for column, event in zip(columns, displayed_events[start:start + 3]):
            link_html = ""
            if event["web_link"]:
                safe_link = escape(event["web_link"], quote=True)
                link_html = f"<a class='dc-alert-link' href='{safe_link}' target='_blank'>Open GDACS details ↗</a>"
            column.markdown(
                f"""
                <div class='dc-alert-card {event['alert_level'].lower()}'>
                    <div class='dc-alert-top'>
                        <div class='dc-alert-type'>{event['icon']} {escape(event['hazard'])}</div>
                        <div class='dc-alert-level'>{escape(event['alert_level'])} alert</div>
                    </div>
                    <div class='dc-alert-place'>{escape(str(event['country']))}</div>
                    <div class='dc-alert-meta'>{escape(str(event['title']))}<br>
                    Severity: {escape(str(event['severity']))}<br>
                    Latest event date: {escape(str(event['updated']))}</div>
                    {link_html}
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_local_snapshot(analysis):
    st.markdown(_HOME_CSS, unsafe_allow_html=True)
    if analysis is None:
        st.info("Select a complete location and click **Analyze Risk** to create a local snapshot.")
        return

    st.markdown("### 📍 Latest Local Analysis")
    risk_class = {"HIGH": "dc-risk-high", "MEDIUM": "dc-risk-medium", "LOW": "dc-risk-low"}.get(
        analysis["overall_risk"], "dc-risk-low"
    )
    drivers_text = ", ".join(analysis.get("overall_drivers", [])) or "No elevated hazards"
    st.markdown(
        f"""
        <div class='dc-snapshot-banner {risk_class}'>
            <div>
                <div class='dc-snapshot-loc'>📍 {analysis['district']}, {analysis['state']}, {analysis['country']}</div>
                <div class='dc-snapshot-coord'>Lat {analysis['lat']}, Lon {analysis['lon']}</div>
                <div class='dc-snapshot-coord'>Primary driver: {drivers_text}</div>
            </div>
            <div class='dc-snapshot-risk'>Overall Risk: {analysis['overall_risk']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    snapshot_hazards = [
        ("Flood Risk", "🌊", analysis["flood_detail"]["level"]),
        ("Earthquake Risk", "🌍", analysis["earthquake_detail"]["level"]),
        ("Volcano Risk", "🌋", analysis["volcano_detail"]["level"]),
        ("Landslide Risk", "⛰️", analysis["landslide_detail"]["level"]),
        ("Storm / Cyclone Risk", "🌀", analysis["cyclone_detail"]["level"]),
        ("Heatwave Risk", "🌡️", analysis["heatwave_detail"]["level"]),
        ("Drought Risk", "🏜️", analysis["drought_detail"]["level"]),
    ]
    first_row = st.columns(3)
    second_row = st.columns(4)
    for column, (label, icon, value) in zip(first_row + second_row, snapshot_hazards):
        level_class = {"HIGH": "dc-risk-high", "MEDIUM": "dc-risk-medium"}.get(value, "dc-risk-low")
        column.markdown(
            f"""
            <div class='dc-metric-card {level_class}'>
                <div class='dc-metric-icon'>{icon}</div>
                <div class='dc-metric-label'>{label}</div>
                <div class='dc-metric-value'>{value}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_home_tab(analysis, map_only=False):
    st.markdown(_HOME_CSS, unsafe_allow_html=True)

    all_global_events, danger_feed_error = get_cached_global_danger_feed()

    elevated_events = [
        event for event in all_global_events
        if event["alert_level"] in ("Red", "Orange")
    ]
    displayed_events = (elevated_events or all_global_events)[:8]

    header_col, updated_col = st.columns([4, 1])
    with header_col:
        st.subheader("🌍 Live Global Disaster Risk Map")
    with updated_col:
        st.markdown(
            f"<div class='dc-updated'>🔄 {datetime.datetime.now().strftime('%I:%M %p')}</div>",
            unsafe_allow_html=True,
        )
    st.markdown(
        "<div class='dc-map-caption'>Countries are shaded by combined earthquake magnitude "
        "reported in the last 24 hours. Alert markers show locations currently monitored by GDACS. "
        "Use the location panel in this tab for a detailed local assessment.</div>",
        unsafe_allow_html=True,
    )

    try:
        world_map = load_world_map()
        earthquakes = get_earthquakes()
        country_scores = get_country_risk_scores(earthquakes)
        max_score = max(country_scores.values()) if country_scores else 0

        for feature in world_map["features"]:
            country_name = feature["properties"]["name"]
            score = country_scores.get(country_name, 0)
            feature["properties"]["color"] = _risk_gradient_color(score, max_score)
            feature["properties"]["risk_score"] = round(score, 1)

        map_col, side_col = st.columns([3, 1])

        with map_col:
            geojson_layer = pdk.Layer(
                "GeoJsonLayer",
                world_map,
                get_fill_color="properties.color",
                get_line_color=[255, 255, 255, 35],
                line_width_min_pixels=0.5,
                pickable=True,
                stroked=True,
                filled=True,
                auto_highlight=True,
                highlight_color=[255, 255, 255, 90],
            )
            map_layers = [geojson_layer]
            if displayed_events:
                alert_points = pd.DataFrame([
                    {
                        **event,
                        "name": event["title"],
                        "risk_score": f"GDACS {event['alert_level']} · {event['hazard']}",
                    }
                    for event in displayed_events
                ])
                map_layers.append(pdk.Layer(
                    "ScatterplotLayer",
                    alert_points,
                    get_position="[lon, lat]",
                    get_fill_color="color",
                    get_line_color=[255, 255, 255, 220],
                    get_radius="radius",
                    radius_min_pixels=5,
                    radius_max_pixels=18,
                    line_width_min_pixels=1,
                    pickable=True,
                ))
            if analysis is not None:
                selected_location = pd.DataFrame([{
                    "lat": analysis["lat"],
                    "lon": analysis["lon"],
                    "name": f"{analysis['district']}, {analysis['state']}",
                    "risk_score": round(analysis["risk_score"], 1),
                }])
                map_layers.append(pdk.Layer(
                    "ScatterplotLayer",
                    selected_location,
                    get_position="[lon, lat]",
                    get_fill_color=[56, 189, 248, 230],
                    get_line_color=[255, 255, 255, 255],
                    get_radius=180000,
                    line_width_min_pixels=2,
                    pickable=True,
                ))
            view_state = pdk.ViewState(latitude=20, longitude=0, zoom=1.3, pitch=0)
            st.pydeck_chart(
                pdk.Deck(
                    layers=map_layers,
                    initial_view_state=view_state,
                    tooltip={"text": "{name}\nRisk score: {risk_score}"},
                ),
                width="stretch",
            )
            st.markdown(
                """
                <div class='dc-legend-row'>
                    <div class='dc-legend-item'><span class='dc-dot' style='background:#22c55e'></span> Safe / Low</div>
                    <div class='dc-legend-item'><span class='dc-dot' style='background:#f97316'></span> Medium Alert</div>
                    <div class='dc-legend-item'><span class='dc-dot' style='background:#ef4444'></span> High Alert</div>
                    <div class='dc-legend-item'><span class='dc-dot' style='background:#38bdf8'></span> Selected place</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with side_col:
            if analysis is not None:
                st.markdown("<div class='dc-side-heading'>📍 Analyzed Location</div>", unsafe_allow_html=True)
                st.markdown(
                    f"<div class='dc-location-card'><div class='dc-location-name'>{analysis['district']}</div><div class='dc-location-meta'>{analysis['state']}, {analysis['country']}<br>Lat {analysis['lat']} · Lon {analysis['lon']}</div><span class='dc-location-risk'>Overall Risk: {analysis['overall_risk']}</span></div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("<div class='dc-side-heading'>📍 Analyzed Location</div>", unsafe_allow_html=True)
                st.caption("Use the location panel above to analyze and highlight a place on this map.")

            st.markdown(
                f"""
                <div class='dc-stat-box'>
                    <div class='dc-stat-num'>{len(earthquakes)}</div>
                    <div class='dc-stat-label'>Earthquakes (last 24h)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(
                f"""
                <div class='dc-stat-box'>
                    <div class='dc-stat-num'>{len(elevated_events)}</div>
                    <div class='dc-stat-label'>Elevated global alerts</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    except Exception as e:
        log_error("Could not load the live world risk map.", exc=e)

    if map_only:
        return

    st.markdown("### 🚨 Global Danger Watch")
    if danger_feed_error:
        st.warning(danger_feed_error)
    elif not displayed_events:
        st.success("No active flood, earthquake, or volcano alerts are currently listed by GDACS.")
    else:
        if elevated_events:
            watch_message = (
                f"{len(elevated_events)} orange/red location alert(s) currently require attention. "
                "These are automatic global alerts; run a local analysis before making decisions."
            )
        else:
            watch_message = (
                "No orange/red alerts are active. Showing lower-level monitored locations for awareness."
            )
        st.markdown(f"<div class='dc-watch-summary'>{watch_message}</div>", unsafe_allow_html=True)

        for start in range(0, len(displayed_events), 2):
            event_columns = st.columns(2)
            for column, event in zip(event_columns, displayed_events[start:start + 2]):
                link_html = ""
                if event["web_link"]:
                    safe_link = escape(event["web_link"], quote=True)
                    link_html = f"<a class='dc-alert-link' href='{safe_link}' target='_blank'>Open GDACS details ↗</a>"
                column.markdown(
                    f"""
                    <div class='dc-alert-card {event['alert_level'].lower()}'>
                        <div class='dc-alert-top'>
                            <div class='dc-alert-type'>{event['icon']} {escape(event['hazard'])}</div>
                            <div class='dc-alert-level'>{escape(event['alert_level'])} alert</div>
                        </div>
                        <div class='dc-alert-place'>{escape(str(event['country']))}</div>
                        <div class='dc-alert-meta'>{escape(str(event['title']))}<br>
                        Severity: {escape(str(event['severity']))}<br>
                        Latest event date: {escape(str(event['updated']))}</div>
                        {link_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.caption("Source: Global Disaster Alert and Coordination System (GDACS). Updated automatically every 5 minutes.")

    if analysis is None:
        st.markdown("---")
        st.write("Open **Live Risk Map**, complete the location panel, and click **Analyze Risk** to get started.")
        return

    st.markdown("---")
    st.subheader("📍 Latest Analysis Snapshot")
    render_local_snapshot(analysis)


def render_location_selection(show_snapshot=True):
    if "analysis" not in st.session_state:
        st.session_state.analysis = None

    def reset_analysis():
        """Hide results as soon as any part of the selected area changes."""
        st.session_state.analysis = None

    st.markdown("### 📍 Select a Place")
    st.caption("Choose the location manually or use voice input, then run the local risk analysis.")
    voice_language_col, voice_input_col = st.columns([1, 3])
    with voice_language_col:
        voice_language_name = st.selectbox(
            "🗣️ Spoken language",
            list(VOICE_INPUT_LANGUAGES),
            index=0,
            key="voice_location_language",
        )
    with voice_input_col:
        voice_audio = st.audio_input(
            "🎙️ Say your district, state, and country",
            help="Example: Dhalai, Tripura, India. Speak all available levels for the best match.",
            key="voice_location_audio",
        )

    if voice_audio is not None:
        audio_bytes = voice_audio.getvalue()
        audio_digest = hashlib.sha256(
            audio_bytes + VOICE_INPUT_LANGUAGES[voice_language_name].encode("utf-8")
        ).hexdigest()
        if st.session_state.get("processed_voice_location") != audio_digest:
            st.session_state.processed_voice_location = audio_digest
            try:
                with st.spinner("Listening and locating the place..."):
                    transcript = transcribe_location_audio(
                        audio_bytes, VOICE_INPUT_LANGUAGES[voice_language_name]
                    )
                    voice_location = resolve_spoken_location(transcript)
                st.session_state.voice_location_transcript = transcript
                if voice_location is None:
                    st.session_state.voice_location_error = (
                        f'Heard “{transcript}”, but could not identify every location level. '
                        "Please say the district, state, and country clearly."
                    )
                else:
                    st.session_state.voice_location_error = None
                    st.session_state.voice_location = voice_location
                    continent_value = voice_location["continent"]
                    country_value = voice_location["country"]
                    state_value = voice_location["state"]
                    st.session_state.selected_continent = continent_value
                    st.session_state[f"selected_country::{continent_value}"] = country_value
                    st.session_state[
                        f"selected_state::{continent_value}::{country_value}"
                    ] = state_value
                    st.session_state[
                        f"selected_district::{country_value}::{state_value}"
                    ] = voice_location["district"]
                    st.session_state.analysis = None
                    st.rerun()
            except Exception as exc:
                st.session_state.voice_location_error = (
                    "The recording could not be understood. Check your internet connection "
                    "and try speaking more slowly."
                )
                log_error("Voice location recognition failed.", exc=exc)

    if st.session_state.get("voice_location_error"):
        st.warning(st.session_state.voice_location_error)
    elif st.session_state.get("voice_location_transcript"):
        st.success(f"🎤 Heard: {st.session_state.voice_location_transcript}")

    location_columns = st.columns(4)
    country_directory = get_countries_by_continent()
    voice_location = st.session_state.get("voice_location") or {}

    with location_columns[0]:
        continent = st.selectbox(
            "Continent", CONTINENTS, index=None,
            placeholder="Select continent", key="selected_continent",
            on_change=reset_analysis,
        )

    countries = country_directory.get(continent, []) if continent else []
    with location_columns[1]:
        country = st.selectbox(
            "Country", countries, index=None, placeholder="Select country",
            disabled=not continent,
            key=f"selected_country::{continent or 'none'}",
            on_change=reset_analysis,
        )

    states = get_states_for_country(country) if country else []
    if country == voice_location.get("country") and voice_location.get("state"):
        states = sorted(set(states) | {voice_location["state"]})
    with location_columns[2]:
        state = st.selectbox(
            "State / Region", states, index=None, placeholder="Select state or region",
            disabled=not country,
            key=f"selected_state::{continent or 'none'}::{country or 'none'}",
            on_change=reset_analysis,
        )

    districts = get_districts_for_state(country, state) if country and state else []
    if (
        country == voice_location.get("country")
        and state == voice_location.get("state")
        and voice_location.get("district")
    ):
        districts = sorted(set(districts) | {voice_location["district"]})
    with location_columns[3]:
        district = st.selectbox(
            "District", districts, index=None, placeholder="Select district",
            disabled=not state,
            key=f"selected_district::{country or 'none'}::{state or 'none'}",
            help="For countries without a district tier, select the equivalent city or locality.",
            on_change=reset_analysis,
        )

    location_complete = all((continent, country, state, district))
    if continent and not countries:
        st.warning("Country data is temporarily unavailable. Please try again shortly.")
    elif country and not states:
        st.warning("State data is temporarily unavailable for this country. Please try again shortly.")
    elif state and not districts:
        st.warning("District data is temporarily unavailable for this state. Please try again shortly.")

    if st.button("Analyze Risk", disabled=not location_complete, type="primary"):
        with st.spinner("Analyzing risk..."):
            try:
                result = run_analysis(district, state, country)
            except Exception as e:
                result = None
                log_error("Something went wrong while analyzing this location.", exc=e)

        if result is None:
            st.error("The selected district could not be located. Please choose another nearby district.")
        else:
            st.session_state.analysis = result
            st.session_state["india_hazard_predictions"] = upsert_india_prediction(
                st.session_state.get("india_hazard_predictions", []), result
            )

    if show_snapshot:
        st.markdown("---")
        render_local_snapshot(st.session_state.analysis)


# =========================================================
#  RENDER: PREDICTION TAB
# =========================================================
def render_prediction_tab(analysis):
    st.markdown(_PREDICTION_CSS, unsafe_allow_html=True)

    if analysis is None:
        st.info("Run an analysis from the **Live Risk Map** view to see predictions here.")
        return

    # ---------- Hero summary ----------
    overall = analysis["overall_risk"]
    hero_cls = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"}.get(overall, "low")
    st.markdown(
        f"""
        <div class="dp-hero dp-hero-{hero_cls}">
            <div>
                <div class="dp-hero-title">🧭 Disaster Prediction — {analysis['district']}, {analysis['state']}</div>
                <div class="dp-hero-sub">{analysis['zone']} · commonly prone to {', '.join(analysis['disasters'])}</div>
            </div>
            <div class="dp-hero-score">
                <div class="dp-hero-score-num">{overall}</div>
                <div class="dp-hero-score-label">Overall Risk · Score {round(analysis['risk_score'], 1)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---------- Location & Weather snapshot ----------
    st.markdown("<div class='dp-section-title'>📍 Location &amp; Weather Snapshot</div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="dp-weather-grid">
            <div class="dp-weather-card">
                <div class="dp-weather-icon">🌡️</div>
                <div class="dp-weather-label">Temperature</div>
                <div class="dp-weather-value">{analysis['temperature']} °C</div>
            </div>
            <div class="dp-weather-card">
                <div class="dp-weather-icon">💨</div>
                <div class="dp-weather-label">Wind Speed</div>
                <div class="dp-weather-value">{analysis['windspeed']} km/h</div>
            </div>
            <div class="dp-weather-card">
                <div class="dp-weather-icon">{"🌧️" if analysis["is_raining"] else "☁️"}</div>
                <div class="dp-weather-label">Rain (6h)</div>
                <div class="dp-weather-value">{round(analysis['rainfall'], 1)} mm</div>
            </div>
            <div class="dp-weather-card">
                <div class="dp-weather-icon">📊</div>
                <div class="dp-weather-label">Risk Score</div>
                <div class="dp-weather-value">{round(analysis['risk_score'], 1)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if analysis["is_raining"]:
        st.success("🌧️ Rain detected in forecast")
    else:
        st.info("☁️ No rain detected")

    # ---------- Core hazards: Flood / Earthquake / Volcano ----------
    st.markdown("<div class='dp-section-title'>🎯 Core Hazard Assessment</div>", unsafe_allow_html=True)

    st.markdown("##### 🌊 Flood")
    _render_hazard_card("flood", "Flood Risk", analysis["flood_detail"])

    if analysis["best_eq"]:
        place_name, magnitude = analysis["best_eq"]
        eq_extra = [f"📍 Nearest event: **{place_name}** — magnitude **{magnitude}**"]
    else:
        eq_extra = ["✅ No recent earthquakes detected nearby"]
    st.markdown("##### 🌍 Earthquake")
    _render_hazard_card(
        "earthquake", "Earthquake Risk", analysis["earthquake_detail"],
        caveat="Reflects near-term aftershock/continued-activity likelihood, not a forecast of a new earthquake.",
        extra_lines=eq_extra,
    )

    if analysis["nearby_volcanoes"]:
        volcano_extra = [
            f"🌋 {v['properties']['place']} — activity level {v['properties']['mag']}"
            for v in analysis["nearby_volcanoes"][:3]
        ]
    else:
        volcano_extra = ["✅ No volcanic activity detected nearby"]
    st.markdown("##### 🌋 Volcano")
    _render_hazard_card(
        "volcano", "Volcano Risk", analysis["volcano_detail"],
        caveat="Reflects unrest likelihood from nearby seismicity, not a forecast of eruption timing.",
        extra_lines=volcano_extra,
    )

    # ---------- Prediction summary strip ----------
    st.markdown("<div class='dp-section-title'>🔮 Prediction Summary</div>", unsafe_allow_html=True)
    p1, p2, p3 = st.columns(3)
    for col, icon, label, value in [
        (p1, "🌊", "Flood Prediction", analysis["flood_prediction"]),
        (p2, "🌍", "Earthquake Prediction", analysis["earthquake_prediction"]),
        (p3, "🌋", "Volcano Prediction", analysis["volcano_prediction"]),
    ]:
        col.markdown(
            f"""
            <div class="dp-weather-card">
                <div class="dp-weather-icon">{icon}</div>
                <div class="dp-weather-label">{label}</div>
                <div class="dp-weather-value">{value}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ---------- Extended hazard predictions ----------
    st.markdown("<div class='dp-section-title'>🧭 Extended Hazard Predictions</div>", unsafe_allow_html=True)

    ext1, ext2 = st.columns(2)
    with ext1:
        _render_hazard_card("landslide", "⛰️ Landslide Risk", analysis["landslide_detail"])
        _render_hazard_card("heatwave", "🌡️ Heatwave Risk", analysis["heatwave_detail"])
    with ext2:
        _render_hazard_card("cyclone", "🌀 Storm / Cyclone Risk", analysis["cyclone_detail"])
        _render_hazard_card("drought", "🏜️ Drought Risk", analysis["drought_detail"])


# =========================================================
#  RENDER: RESPONSE TAB
# =========================================================
def render_response_tab(analysis):
    """Improved Emergency Response tab with modern card-based UI,
    visual capacity indicators, and better information hierarchy."""
    st.markdown(_RESPONSE_CSS, unsafe_allow_html=True)

    if analysis is None:
        st.info("Run an analysis from the **Live Risk Map** view to see emergency response options here.")
        return

    if not analysis["mas_active"]:
        st.markdown("""
        <div class="er-standby">
            <div class="er-standby-icon">✅</div>
            <div class="er-standby-title">Emergency Response on Standby</div>
            <div class="er-standby-text">Risk levels are currently low. The emergency response system remains on standby.<br>No immediate mobilization is required.</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Hero Banner ──
    st.markdown(f"""
    <div class="er-hero">
        <div class="er-hero-title">🚨 Emergency Response System Activated</div>
        <div class="er-hero-sub">
            Real-time resource coordination for <b>{analysis['district']}, {analysis['state']}</b><br>
            Overall Risk: <b>{analysis['overall_risk']}</b> · Risk Score: <b>{round(analysis['risk_score'], 1)}</b>
        </div>
        <div class="er-hero-badge">
            <span class="pulse"></span>
            Live Monitoring Active
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Disclaimer ──
    st.markdown("""
    <div class="er-disclaimer">
        <b>📡 Data Source Notice:</b> Locations marked <b>🟢 Live</b> are sourced from OpenStreetMap. 
        Where live coverage is sparse, <b>🔧 Estimated</b> entries fill gaps with modeled data. 
        Capacity figures (beds, ambulances, occupancy) are always modeled — no public real-time feed exists for facility status.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Hazards triggering response")
    for hazard, detail in analysis["response_hazards"].items():
        label = HAZARD_DISPLAY_NAMES.get(hazard, hazard.title())
        reasons = "; ".join(detail.get("reasons", []))
        st.markdown(
            f"**{escape(label)} — {escape(str(detail['level']))}**"
            + (f"<br>{escape(reasons)}" if reasons else ""),
            unsafe_allow_html=True,
        )

    # ── Quick Stats ──
    _render_quick_stats(analysis)

    # ── Resource Map ──
    category_colors = {
        "Hospital": [220, 30, 30], "Clinic": [220, 30, 30],
        "Restaurant": [255, 165, 0], "Cafe": [255, 165, 0],
        "Fast Food": [255, 165, 0], "Marketplace": [255, 165, 0],
        "Supermarket": [255, 165, 0], "Food Resource": [255, 165, 0],
        "Food Distribution Center": [255, 165, 0],
        "Relief Shelter": [150, 50, 200], "Emergency Assembly Point": [150, 50, 200],
        "Ambulance Station": [0, 200, 200],
        "Police Station": [30, 90, 220],
        "Fire Station": [230, 90, 20],
        "Blood Bank": [230, 20, 120],
        "NGO / Aid Organization": [50, 160, 60],
        "Rescue Team": [90, 200, 90],
        "Community Kitchen": [200, 180, 30],
    }
    all_resource_lists = (
        analysis["hospitals"][:10] + analysis["food_places"][:10] + analysis["shelters"][:6]
        + analysis["ambulance_stations"][:6] + analysis["police_stations"][:4]
        + analysis["fire_stations"][:4] + analysis["blood_banks"][:4]
        + analysis["ngos"][:4] + analysis["rescue_teams"][:4] + analysis["community_kitchens"][:4]
    )
    map_points = [
        {"name": _resource_display_name(r["name"]), "lat": r["lat"], "lon": r["lon"],
         "color": category_colors.get(r["type"], [120, 120, 120]), "kind": r["type"]}
        for r in all_resource_lists
    ]

    if map_points:
        st.markdown('<div class="er-section-title">🗺️ Emergency Resources Map</div>', unsafe_allow_html=True)
        points_df = pd.DataFrame(map_points)
        user_df = pd.DataFrame([{"lat": analysis["lat"], "lon": analysis["lon"]}])

        resource_layer = pdk.Layer(
            "ScatterplotLayer", points_df,
            get_position="[lon, lat]", get_fill_color="color", get_radius=280, pickable=True,
        )
        user_layer = pdk.Layer(
            "ScatterplotLayer", user_df,
            get_position="[lon, lat]", get_fill_color=[30, 90, 220], get_radius=400,
        )
        view_state = pdk.ViewState(latitude=analysis["lat"], longitude=analysis["lon"], zoom=10)
        st.pydeck_chart(pdk.Deck(
            layers=[resource_layer, user_layer], initial_view_state=view_state,
            tooltip={"text": "{name} ({kind})"},
        ))
        st.caption("🔵 Your location — colors correspond to resource types shown below.")

    # ── Routes first: evacuation guidance and hospital access ──
    _render_route_section(analysis)

    # ── Separate resource groups ──
    _render_resource_group("Hospitals & Clinics", "🏥", analysis["hospitals"], expanded=True, error=analysis.get("hospital_error"))
    _render_resource_group("Food & Relief", "🍞", analysis["food_places"], expanded=True, error=analysis.get("food_error"))
    _render_resource_group("Shelters & Evacuation Centers", "🏠", analysis["shelters"], expanded=True)
    _render_resource_group("Ambulance Stations", "🚑", analysis["ambulance_stations"])
    _render_resource_group("Police Stations", "👮", analysis["police_stations"])
    _render_resource_group("Fire Stations", "🚒", analysis["fire_stations"])
    _render_resource_group("Blood Banks", "🩸", analysis["blood_banks"])
    _render_resource_group("NGOs & Aid Organizations", "🤝", analysis["ngos"])
    _render_resource_group("Rescue Teams", "🚁", analysis["rescue_teams"])
    _render_resource_group("Community Kitchens", "🍲", analysis["community_kitchens"])

    # ── Dispatch, routes, and coordination ──
    if analysis.get("ambulance_info"):
        st.markdown('<div class="er-section-title">🚑 Ambulance Dispatch System</div>', unsafe_allow_html=True)
        _render_ambulance_section(analysis["ambulance_info"])


# =========================================================
#  RENDER: ANALYTICS TAB
# =========================================================
def render_analytics_tab(analysis):
    if analysis is None:
        st.info("Run an analysis from the **Live Risk Map** view to see analytics here.")
        return

    st.markdown(_ANALYTICS_CSS, unsafe_allow_html=True)

    overall = analysis["overall_risk"]
    warning_count = len(analysis.get("early_warning_alerts", []))
    rain_series = analysis.get("rain_24h") or []
    temp_series = analysis.get("temp_24h") or []
    peak_rain = max(rain_series, default=0)
    temp_range = (max(temp_series) - min(temp_series)) if temp_series else 0

    st.markdown(
        f"<div class='an-hero'><div class='an-hero-top'><div><div class='an-hero-title'>📊 Analytics Overview</div><div class='an-hero-sub'>Live conditions for {analysis['district']}, {analysis['state']} · {analysis['current_date']} {analysis['current_time']}</div></div><div class='an-hero-score'><div class='an-hero-score-value'>{overall}</div><div class='an-hero-score-label'>Overall Risk · {round(analysis['risk_score'], 1)} score</div></div></div></div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f"<div class='an-kpi-grid'><div class='an-kpi'><div class='an-kpi-label'>🌧️ Rainfall · 6 hours</div><div class='an-kpi-value'>{round(analysis['rainfall'], 1)} mm</div><div class='an-kpi-note'>Peak next 24h: {round(peak_rain, 1)} mm</div></div><div class='an-kpi'><div class='an-kpi-label'>🌡️ Current temperature</div><div class='an-kpi-value'>{analysis['temperature']} °C</div><div class='an-kpi-note'>Forecast range: {round(temp_range, 1)} °C</div></div><div class='an-kpi'><div class='an-kpi-label'>💨 Wind speed</div><div class='an-kpi-value'>{analysis['windspeed']} km/h</div><div class='an-kpi-note'>{'Rain detected' if analysis['is_raining'] else 'No rain detected'}</div></div><div class='an-kpi'><div class='an-kpi-label'>⚠️ Active warnings</div><div class='an-kpi-value'>{warning_count}</div><div class='an-kpi-note'>Across monitored hazards</div></div></div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='an-section'>📈 24-Hour Weather Forecast</div>", unsafe_allow_html=True)
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        fig, ax = plt.subplots(figsize=(7, 3.4))
        fig.patch.set_facecolor("#0f1117")
        ax.set_facecolor("#171a22")
        ax.plot(range(len(rain_series)), rain_series, color="#38bdf8", linewidth=2.5, marker="o", markersize=3)
        ax.fill_between(range(len(rain_series)), rain_series, color="#38bdf8", alpha=.12)
        ax.set_title("Rainfall forecast", color="white", loc="left", fontsize=12, fontweight="bold")
        ax.set_xlabel("Hours ahead", color="#9ca8ba")
        ax.set_ylabel("Millimetres", color="#9ca8ba")
        ax.tick_params(colors="#9ca8ba")
        ax.grid(axis="y", color="#334155", alpha=.45)
        for spine in ax.spines.values():
            spine.set_color("#334155")
        st.pyplot(fig, width="stretch")
        plt.close(fig)
    with chart_col2:
        fig, ax = plt.subplots(figsize=(7, 3.4))
        fig.patch.set_facecolor("#0f1117")
        ax.set_facecolor("#171a22")
        ax.plot(range(len(temp_series)), temp_series, color="#fb923c", linewidth=2.5, marker="o", markersize=3)
        ax.fill_between(range(len(temp_series)), temp_series, color="#fb923c", alpha=.12)
        ax.set_title("Temperature forecast", color="white", loc="left", fontsize=12, fontweight="bold")
        ax.set_xlabel("Hours ahead", color="#9ca8ba")
        ax.set_ylabel("Degrees Celsius", color="#9ca8ba")
        ax.tick_params(colors="#9ca8ba")
        ax.grid(axis="y", color="#334155", alpha=.45)
        for spine in ax.spines.values():
            spine.set_color("#334155")
        st.pyplot(fig, width="stretch")
        plt.close(fig)

    st.markdown("<div class='an-section'>🧭 Risk Profile by Hazard</div>", unsafe_allow_html=True)

    hazard_keys = ["flood", "landslide", "cyclone", "heatwave", "drought", "earthquake", "volcano"]
    hazard_labels = {
        "flood": "Flood", "landslide": "Landslide", "cyclone": "Storm/Cyclone",
        "heatwave": "Heatwave", "drought": "Drought", "earthquake": "Earthquake",
        "volcano": "Volcano",
    }
    detail_map = {
        "flood": analysis["flood_detail"], "landslide": analysis["landslide_detail"],
        "cyclone": analysis["cyclone_detail"], "heatwave": analysis["heatwave_detail"],
        "drought": analysis["drought_detail"], "earthquake": analysis["earthquake_detail"],
        "volcano": analysis["volcano_detail"],
    }
    level_colors = {"HIGH": "#c0392b", "MEDIUM": "#e2a712", "LOW": "#3a8fd8", "NONE": "#27ae60"}

    labels = [hazard_labels[k] for k in hazard_keys]
    probs = [detail_map[k]["probability_pct"] for k in hazard_keys]
    confs = [detail_map[k]["confidence_pct"] for k in hazard_keys]
    levels = [detail_map[k]["level"] for k in hazard_keys]
    bar_colors = [level_colors.get(lvl, "#999999") for lvl in levels]

    fig, ax = plt.subplots(figsize=(10, 4.5))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#171a22")
    x = list(range(len(hazard_keys)))
    width = .36
    ax.bar([i - width / 2 for i in x], probs, width=width, color=bar_colors, label="Probability")
    ax.bar([i + width / 2 for i in x], confs, width=width, color="#94a3b8", alpha=.72, label="Confidence")
    ax.set_xticks(x)
    chart_labels = [hazard_labels[k].replace("Storm/Cyclone", "Storm\nCyclone") for k in hazard_keys]
    ax.set_xticklabels(chart_labels, rotation=0, ha="center")
    ax.set_ylabel("Percent", color="#cbd5e1")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, labelcolor="white")
    ax.grid(axis="y", color="#334155", alpha=.45)
    ax.tick_params(colors="#9ca8ba", axis="y")
    ax.tick_params(axis="x", colors="#cbd5e1", labelsize=9, pad=8)
    for spine in ax.spines.values():
        spine.set_color("#334155")
    st.pyplot(fig)
    plt.close(fig)

    disaster_table = pd.DataFrame({
        "Hazard": labels,
        "Risk Level": levels,
        "Probability (%)": probs,
        "Confidence (%)": confs,
        "Expected Window": [detail_map[k]["expected_window"] for k in hazard_keys],
    })
    st.dataframe(disaster_table, width="stretch", hide_index=True)

    if analysis.get("early_warning_alerts"):
        st.markdown("<div class='an-section'>🚨 Early-Warning Alerts</div>", unsafe_allow_html=True)
        for alert in analysis["early_warning_alerts"]:
            if isinstance(alert, dict):
                hazard = escape(str(alert.get("hazard", "Hazard")))
                level = escape(str(alert.get("level", "WARNING")))
                probability = escape(str(alert.get("probability_pct", "—")))
                confidence = escape(str(alert.get("confidence_pct", "—")))
                window = escape(str(alert.get("window", "Monitor conditions")))
                reasons = " • ".join(escape(str(reason)) for reason in alert.get("reasons", []))
                actions = " • ".join(escape(str(action)) for action in alert.get("actions", []))
                alert_html = (
                    f"<div class='an-alert'><div class='an-alert-head'><span>⚠️ {hazard}</span><span>{level}</span></div>"
                    f"<div class='an-alert-meta'>Probability {probability}% · Confidence {confidence}% · {window}</div>"
                    f"<div class='an-alert-detail'><b>Why:</b> {reasons}</div>"
                    f"<div class='an-alert-actions'><b>Recommended:</b> {actions}</div></div>"
                )
            else:
                alert_html = f"<div class='an-alert'>⚠️ {escape(str(alert))}</div>"
            st.markdown(alert_html, unsafe_allow_html=True)

    st.markdown("<div class='an-section'>🗺️ Location & Resource Context</div>", unsafe_allow_html=True)
    st.image(_build_location_map_png(analysis, dark_theme=True), width="stretch")


# =========================================================
#  RENDER: REPORT TAB
# =========================================================
def render_report_tab(analysis):
    if analysis is None:
        st.info("Run an analysis from the **Live Risk Map** view to generate a report.")
        return

    st.markdown(_REPORT_CSS, unsafe_allow_html=True)
    st.markdown(
        f"<div class='report-hero'><div class='report-title'>📄 Disaster Analysis Report</div><div class='report-sub'>{analysis['district']}, {analysis['state']} · {analysis['current_date']} {analysis['current_time']}</div></div>",
        unsafe_allow_html=True,
    )

    try:
        pdf_bytes = create_pdf(analysis)
    except Exception as e:
        log_error("PDF generation failed.", exc=e)
        pdf_bytes = None

    if pdf_bytes:
        st.markdown("<div class='report-panel'><div class='report-panel-title'>📑 Full PDF report</div>Complete analysis with charts, hazards, recommendations, and emergency resources.</div>", unsafe_allow_html=True)
        st.download_button(label="📄 Download PDF Report", data=pdf_bytes, file_name="disaster_report.pdf", mime="application/pdf")

    selected_audio_name = st.selectbox("🎧 Audio language", list(AUDIO_LANGUAGES), index=0)
    selected_audio_code = AUDIO_LANGUAGES[selected_audio_name]
    audio_source = _sanitize_for_speech(build_audio_narrative(analysis))
    audio_request_key = hashlib.sha256(
        f"{selected_audio_code}\0{audio_source}".encode("utf-8")
    ).hexdigest()

    if st.button("🎙️ Generate audio briefing", type="primary", key="generate_audio_report"):
        try:
            with st.spinner(f"Generating the briefing in {selected_audio_name}..."):
                generated_audio = generate_audio_report(analysis, language=selected_audio_code)
            audio_filename = f"disaster_audio_report_{selected_audio_code}.mp3"
            with open(audio_filename, "wb") as audio_file:
                audio_file.write(generated_audio)
            st.session_state.generated_audio_report = {
                "key": audio_request_key,
                "bytes": generated_audio,
                "filename": audio_filename,
            }
        except Exception as e:
            st.session_state.pop("generated_audio_report", None)
            log_error(f"Could not generate the {selected_audio_name} audio briefing.", exc=e)
            st.info("The translation or speech service may be busy. Wait briefly, then press Generate again.")

    cached_audio = st.session_state.get("generated_audio_report", {})
    if cached_audio.get("key") == audio_request_key:
        audio_bytes = cached_audio["bytes"]
        audio_filename = cached_audio["filename"]
        st.markdown(f"<div class='report-panel'><div class='report-panel-title'>🎧 Audio briefing · {selected_audio_name}</div>Listen to a translated spoken summary of the same analysis.</div>", unsafe_allow_html=True)
        st.audio(audio_bytes, format="audio/mpeg")
        st.caption(f"Saved as `{os.path.abspath(audio_filename)}`")
        st.download_button(label="🎵 Download Audio Report", data=audio_bytes, file_name=audio_filename, mime="audio/mpeg")
# main.py

import streamlit as st
import datetime
from utils.logger import setup_logger

# Import the tab rendering functions cleanly from the ui package
from ui import (
    render_danger_locations_tab,
    render_home_tab,
    render_location_selection,
    render_prediction_tab,
    render_response_tab,
    render_analytics_tab,
    render_report_tab,
    render_india_hazard_map,
)

# Initialize logging for the application
setup_logger()

def main():
    # Set up the main page configuration
    st.set_page_config(page_title="Disaster Copilot", page_icon="🌍", layout="wide")

    # App Header
    title_col, time_col = st.columns([4, 1])
    with title_col:
        st.title("🌍 Disaster Copilot")
        st.caption("Real-time global monitoring and location-level disaster intelligence")
    with time_col:
        now = datetime.datetime.now()
        st.markdown(
            f"<div style='text-align:right;color:#94a3b8;font-size:.78rem;padding-top:18px'>"
            f"{now.strftime('%d %b %Y')}<br>{now.strftime('%I:%M %p')}</div>",
            unsafe_allow_html=True,
        )

    # Initialize the global analysis state if it doesn't exist yet
    if "analysis" not in st.session_state:
        st.session_state.analysis = None
    if "india_hazard_predictions" not in st.session_state:
        st.session_state.india_hazard_predictions = []

    # Define the main tabs of the dashboard
    (
        tab_global, tab_india, tab_pred,
        tab_resp, tab_analytics, tab_report,
    ) = st.tabs(
        [
            "🌍 Global Risk", "🇮🇳 India Regional Hazard Map", "🌪️ Prediction", "🚑 Response",
            "📊 Analytics", "📄 Report",
        ]
    )

    # Route to the appropriate rendering function for each tab
    with tab_global:
        danger_view, map_view = st.tabs(["🚨 Danger Locations", "🌍 Live Risk Map"])
        with danger_view:
            render_danger_locations_tab()
        with map_view:
            render_home_tab(st.session_state.analysis, map_only=True)
            with st.expander("📍 Select a place for local analysis", expanded=False):
                render_location_selection(show_snapshot=False)

    with tab_india:
        render_india_hazard_map(st.session_state.india_hazard_predictions)

    with tab_pred:
        render_prediction_tab(st.session_state.analysis)
        
    with tab_resp:
        render_response_tab(st.session_state.analysis)
        
    with tab_analytics:
        render_analytics_tab(st.session_state.analysis)
        
    with tab_report:
        render_report_tab(st.session_state.analysis)

if __name__ == "__main__":
    main()
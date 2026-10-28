# ui/__init__.py

"""
User Interface package for Disaster Copilot.
This module exposes the main tab rendering functions and layout components
used to construct the Streamlit dashboard.
"""

from .tabs import (
    render_danger_locations_tab,
    render_home_tab,
    render_local_snapshot,
    render_location_selection,
    render_prediction_tab,
    render_response_tab,
    render_analytics_tab,
    render_report_tab,
)
from .india_map import render_india_hazard_map

__all__ = [
    "render_danger_locations_tab",
    "render_home_tab",
    "render_local_snapshot",
    "render_location_selection",
    "render_prediction_tab",
    "render_response_tab",
    "render_analytics_tab",
    "render_report_tab",
    "render_india_hazard_map",
]
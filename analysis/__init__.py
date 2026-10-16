# analysis/__init__.py

"""
Hazard Analysis package for Disaster Copilot.
This module handles all external data ingestion (weather, seismic) 
and the predictive modeling engine.
"""

from .engine import run_analysis
from .seismic import (
    get_cached_global_danger_feed,
    get_earthquakes,
    get_country_risk_scores,
    _risk_gradient_color
)

__all__ = [
    "run_analysis",
    "get_cached_global_danger_feed",
    "get_earthquakes",
    "get_country_risk_scores",
    "_risk_gradient_color",
]
# config/__init__.py

"""
Configuration package for Disaster Copilot.
This module exposes global settings, constants, and UI styles.
"""

# Import UI Styles
from .styles import (
    _RESPONSE_CSS,
    _HOME_CSS,
    _PREDICTION_CSS,
    _ANALYTICS_CSS,
    _REPORT_CSS,
)

# Import Settings & Constants
from .settings import (
    _RESOURCE_TYPE_STYLES,
    _STATUS_CLASS,
    _FOOD_TYPE_LABELS,
    GDACS_EVENT_NAMES,
    CORE_DANGER_EVENT_TYPES,
    GDACS_EVENT_ICONS,
    GDACS_ALERT_COLORS,
    CONTINENTS,
    COUNTRIES_BY_CONTINENT,
    FALLBACK_LOCATIONS,
    INDIA_RISK_SCAN_LOCATIONS,
    OVERPASS_REQUEST_TIMEOUT_S,
    OVERPASS_TOTAL_BUDGET_S,
    CATEGORY_LABELS,
    NAME_POOLS,
    RESOURCE_LOCATION_LABELS,
    MAX_SCATTER_RADIUS_KM,
    STATUS_OPTIONS,
    SEVERITY_PROFILES,
    RESOURCE_COUNT_RANGES,
    PREPAREDNESS_LEVELS,
    HAZARD_DISPLAY_NAMES,
    AUDIO_LANGUAGES,
    VOICE_INPUT_LANGUAGES,
)

# Define what is available when someone uses `from config import *`
__all__ = [
    # Styles
    "_RESPONSE_CSS",
    "_HOME_CSS",
    "_PREDICTION_CSS",
    "_ANALYTICS_CSS",
    "_REPORT_CSS",
    
    # Mappings & Types
    "_RESOURCE_TYPE_STYLES",
    "_STATUS_CLASS",
    "_FOOD_TYPE_LABELS",
    "CATEGORY_LABELS",
    "NAME_POOLS",
    "RESOURCE_LOCATION_LABELS",
    
    # GDACS
    "GDACS_EVENT_NAMES",
    "CORE_DANGER_EVENT_TYPES",
    "GDACS_EVENT_ICONS",
    "GDACS_ALERT_COLORS",
    
    # Geography
    "CONTINENTS",
    "COUNTRIES_BY_CONTINENT",
    "FALLBACK_LOCATIONS",
    "INDIA_RISK_SCAN_LOCATIONS",
    
    # API Limits
    "OVERPASS_REQUEST_TIMEOUT_S",
    "OVERPASS_TOTAL_BUDGET_S",
    
    # Simulation Math
    "MAX_SCATTER_RADIUS_KM",
    "STATUS_OPTIONS",
    "SEVERITY_PROFILES",
    "RESOURCE_COUNT_RANGES",
    
    # General Config
    "PREPAREDNESS_LEVELS",
    "HAZARD_DISPLAY_NAMES",
    "AUDIO_LANGUAGES",
    "VOICE_INPUT_LANGUAGES",
]
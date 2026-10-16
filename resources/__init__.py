# resources/__init__.py

"""
Emergency Response Resources package for Disaster Copilot.
Handles fetching live civic infrastructure data, falling back to simulated estimates,
and routing pathfinding.
"""

from .discovery import (
    fetch_all_live_resources,
    get_nearby_hospitals,
    get_food_places,
    get_civic_resource
)

from .estimates import (
    generate_ambulance_data,
    attach_estimated_metrics,
    augment_with_simulated
)

from .routing import dijkstra

__all__ = [
    "fetch_all_live_resources",
    "get_nearby_hospitals",
    "get_food_places",
    "get_civic_resource",
    "generate_ambulance_data",
    "attach_estimated_metrics",
    "augment_with_simulated",
    "dijkstra"
]
# resources/estimates.py

import random
import datetime
import re
from math import radians, cos, sin, pi

from config.settings import (
    CATEGORY_LABELS,
    NAME_POOLS,
    RESOURCE_LOCATION_LABELS,
    MAX_SCATTER_RADIUS_KM,
    STATUS_OPTIONS,
    SEVERITY_PROFILES,
    RESOURCE_COUNT_RANGES,
)
from utils.geo import haversine_km


def _resource_display_name(name):
    """Remove internal simulation suffixes from names."""
    return re.sub(r"\s+\(\d+\)$", "", str(name)).strip()


def generate_ambulance_data(hospitals):
    ambulance_data = []
    for h in hospitals[:3]:
        name = h.get("name", "Hospital")
        total = random.randint(2, 10)
        dispatched = random.randint(1, total)
        ambulance_data.append({"name": name, "total": total, "dispatched": dispatched})
    return ambulance_data


def get_severity_profile(severity):
    return SEVERITY_PROFILES.get(severity, SEVERITY_PROFILES["LOW"])


def get_resource_count_range(category, severity):
    severity_ranges = RESOURCE_COUNT_RANGES.get(severity, RESOURCE_COUNT_RANGES["LOW"])
    return severity_ranges.get(category, (1, 2))


def estimate_travel_time_min(distance_km, category):
    speed_kmh = 45 if category in ("ambulance_station", "hospital") else 30
    base_minutes = (distance_km / speed_kmh) * 60
    return max(1, round(base_minutes + random.uniform(-2, 5)))


def simulate_capacity_metrics(category, severity):
    """Generates plausible operational metrics for a resource. These are
    always model estimates (there is no public real-time feed for hospital
    bed occupancy, ambulance fleet status, etc.)."""
    profile = get_severity_profile(severity)
    occ_lo, occ_hi = profile["occupancy_range"]
    occupancy_pct = random.randint(occ_lo, occ_hi)
    status = random.choices(STATUS_OPTIONS, weights=profile["status_weights"], k=1)[0]

    metrics = {
        "occupancy_pct": occupancy_pct,
        "status": status,
        "last_updated": datetime.datetime.now().strftime("%I:%M %p"),
    }

    if category in ("hospital", "clinic"):
        capacity = random.randint(40, 300)
        icu_beds = random.randint(4, max(5, capacity // 12))
        metrics.update({
            "capacity": capacity,
            "beds_available": max(0, round(capacity * (100 - occupancy_pct) / 100)),
            "icu_beds": icu_beds,
            "icu_available": max(0, round(icu_beds * (100 - min(occupancy_pct + 15, 100)) / 100)),
            "ambulances": random.randint(1, 8),
            "doctors_on_duty": random.randint(4, 45),
        })
    elif category == "ambulance_station":
        fleet = random.randint(3, 15)
        dispatched = round(fleet * occupancy_pct / 100)
        metrics.update({
            "fleet_size": fleet,
            "ambulances_available": max(0, fleet - dispatched),
            "ambulances_dispatched": dispatched,
        })
    elif category in ("shelter", "food_distribution_center", "community_kitchen"):
        capacity = random.randint(80, 2500)
        metrics.update({
            "capacity": capacity,
            "current_occupants": round(capacity * occupancy_pct / 100),
        })
    elif category in ("police_station", "fire_station"):
        personnel = random.randint(6, 45)
        metrics.update({
            "personnel": personnel,
            "deployed": round(personnel * occupancy_pct / 100),
            "vehicles": random.randint(2, 10),
        })
    elif category == "blood_bank":
        metrics.update({"blood_units_available": random.randint(50, 1500)})
    elif category in ("ngo", "rescue_team"):
        volunteers = random.randint(5, 60)
        metrics.update({
            "volunteers": volunteers,
            "deployed": round(volunteers * occupancy_pct / 100),
        })

    return metrics


def _scatter_point(lat, lon, max_radius_km):
    """Random point within max_radius_km of (lat, lon), roughly uniform."""
    angle = random.uniform(0, 2 * pi)
    radius_km = random.uniform(1, max_radius_km)
    d_lat = (radius_km / 111.0) * cos(angle)
    lon_scale = cos(radians(lat)) or 1e-6
    d_lon = (radius_km / (111.0 * lon_scale)) * sin(angle)
    return lat + d_lat, lon + d_lon


def _pick_simulated_name(category, district, index):
    template = random.choice(NAME_POOLS.get(category, ["{district} Emergency Resource"]))
    name = template.format(district=district or "Local")
    location_label = RESOURCE_LOCATION_LABELS[(index - 1) % len(RESOURCE_LOCATION_LABELS)]
    return f"{name} — {location_label}"


def generate_simulated_resource(category, lat, lon, district, severity, index):
    max_radius = MAX_SCATTER_RADIUS_KM.get(category, 12)
    r_lat, r_lon = _scatter_point(lat, lon, max_radius)
    distance_km = round(haversine_km(lat, lon, r_lat, r_lon), 1)

    resource = {
        "name": _pick_simulated_name(category, district, index),
        "type": CATEGORY_LABELS.get(category, category.replace("_", " ").title()),
        "address": f"Near {district or 'the analyzed location'} (exact address not mapped)",
        "contact": None,
        "lat": r_lat,
        "lon": r_lon,
        "distance_km": distance_km,
        "travel_time_min": estimate_travel_time_min(distance_km, category),
        "source": "estimated",
    }
    resource.update(simulate_capacity_metrics(category, severity))
    return resource


def attach_estimated_metrics(items, category, severity):
    """Adds operational metrics (beds, occupancy, status, etc.) to items
    that don't already have them — used for live OSM results."""
    for item in items:
        item.setdefault("source", "live")
        if "occupancy_pct" not in item:
            item.update(simulate_capacity_metrics(category, severity))
        if "travel_time_min" not in item:
            item["travel_time_min"] = estimate_travel_time_min(item["distance_km"], category)
    return items


def augment_with_simulated(live_items, category, lat, lon, district, severity, min_count=None):
    """Pads a live-results list up to a severity-appropriate count with
    clearly-labeled simulated resources."""
    if min_count is None:
        min_count = random.randint(*get_resource_count_range(category, severity))

    combined = list(live_items)
    index = 1
    while len(combined) < min_count:
        combined.append(generate_simulated_resource(category, lat, lon, district, severity, index))
        index += 1

    combined.sort(key=lambda r: r["distance_km"])
    seen_names = {}
    for resource in combined:
        base_name = _resource_display_name(resource.get("name", "Resource"))
        duplicate_number = seen_names.get(base_name, 0)
        if duplicate_number:
            label = RESOURCE_LOCATION_LABELS[duplicate_number % len(RESOURCE_LOCATION_LABELS)]
            resource["name"] = f"{base_name} — {label}"
        seen_names[base_name] = duplicate_number + 1
    return combined
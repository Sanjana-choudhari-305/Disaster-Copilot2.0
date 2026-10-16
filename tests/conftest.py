import pytest


@pytest.fixture
def analysis_data():
    return {
        "district": "Mysuru",
        "state": "Karnataka",
        "country": "India",
        "overall_risk": "LOW",
        "risk_score": 22.5,
        "mas_active": False,
        "earthquake_risk": "LOW",
        "best_eq": None,
        "flood_risk": "LOW",
        "rainfall": 3.5,
        "volcano_risk": "NONE",
        "safe_path": [],
        "hospitals": [],
        "shelters": [],
        "food_places": [],
        "current_date": "16 October 2026",
        "current_time": "10:00 AM",
        "zone": "Tropical Region",
        "disasters": ["Heavy Rainfall", "Floods"],
        "temperature": 29,
        "windspeed": 12,
        "flood_prediction": "LOW",
        "nearby_volcanoes": [],
    }

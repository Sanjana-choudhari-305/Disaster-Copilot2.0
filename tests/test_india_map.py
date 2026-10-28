import pytest

from ui.india_map import (
    SCAN_HAZARD_WEIGHTS,
    __all__ as india_map_exports,
    _calibrate_scan_risk,
    _india_prediction_record,
    _popup_html,
    _search_feature,
    _severity_style,
    upsert_india_prediction,
)


def test_prediction_upsert_is_exported_from_india_map_module():
    assert "upsert_india_prediction" in india_map_exports


def _hazard_detail(level, probability, confidence=70):
    return {
        "level": level,
        "probability_pct": probability,
        "confidence_pct": confidence,
        "actions": [],
    }


def test_india_prediction_upsert_replaces_same_location_and_ignores_outside_india():
    first = {
        "country": "India", "district": "Kirandul", "state": "Chhattisgarh",
        "lat": 18.63, "lon": 81.25, "overall_risk": "HIGH", "risk_score": 93.1,
        "hazard_scores": {"landslide": 97, "cyclone": 99, "flood": 48},
        "landslide_detail": {"probability_pct": 97, "actions": ["Move to safer ground."]},
    }
    updated = {**first, "risk_score": 75.0}
    outside_india = {**first, "country": "Nepal"}

    predictions = upsert_india_prediction([], first)
    predictions = upsert_india_prediction(predictions, {
        **first, "district": "Mysuru", "state": "Karnataka",
        "lat": 12.3, "lon": 76.6,
    })
    predictions = upsert_india_prediction(predictions, updated)
    predictions = upsert_india_prediction(predictions, outside_india)

    assert len(predictions) == 2
    assert predictions[-1]["location_name"] == "Kirandul, Chhattisgarh"
    assert predictions[-1]["risk_score"] == 75.0
    assert predictions[-1]["revision"] == 2
    assert _india_prediction_record({**first, "lat": float("nan")}) is None


def test_risk_score_thresholds_drive_regional_map_colors():
    assert _severity_style(70) == ("#D32F2F", "red")
    assert _severity_style(40) == ("#FFA000", "orange")
    assert _severity_style(39.9) == ("#388E3C", "green")


def test_scan_calibration_keeps_isolated_moderate_signal_green():
    hazards = {
        name: _hazard_detail("NONE", 5)
        for name in SCAN_HAZARD_WEIGHTS
    }
    hazards["flood"] = _hazard_detail("MEDIUM", 50)

    level, score, _ = _calibrate_scan_risk(hazards)

    assert level == "LOW"
    assert score < 40


def test_scan_calibration_needs_confirmed_severe_evidence_for_red():
    hazards = {
        name: _hazard_detail("NONE", 5)
        for name in SCAN_HAZARD_WEIGHTS
    }
    hazards["cyclone"] = _hazard_detail("HIGH", 95, confidence=90)

    level, score, _ = _calibrate_scan_risk(hazards)

    assert level == "HIGH"
    assert score >= 70


def test_scan_calibration_uses_multiple_hazards_for_notable_orange():
    hazards = {
        name: _hazard_detail("NONE", 5)
        for name in SCAN_HAZARD_WEIGHTS
    }
    hazards["flood"] = _hazard_detail("MEDIUM", 80, confidence=80)
    hazards["landslide"] = _hazard_detail("MEDIUM", 80, confidence=80)

    level, score, _ = _calibrate_scan_risk(hazards)

    assert level == "MEDIUM"
    assert 40 <= score < 70


def test_search_feature_indexes_location_and_includes_popup():
    feature = _search_feature({
        "location_name": "Kirandul, Chhattisgarh",
        "lat": 18.63,
        "lon": 81.25,
        "overall_risk": "HIGH",
        "risk_score": 93.1,
        "hazard_scores": {},
        "hazards": {},
    })

    assert feature["geometry"]["coordinates"] == [81.25, 18.63]
    assert feature["properties"]["name"] == "Kirandul, Chhattisgarh"
    assert "HIGH · 93.1" in feature["properties"]["popup_html"]


def test_monitoring_point_scan_uses_composite_hazard_score():
    from ui.india_map import _score_scan_location

    location = {
        "district": "Kirandul", "state": "Chhattisgarh",
        "lat": 18.6363, "lon": 81.2583,
    }
    forecast = {
        "current_weather": {"temperature": 42, "windspeed": 8},
        "hourly": {
            "precipitation": [0, 0, 0, 0, 0, 0],
            "temperature_2m": [42] * 24,
            "relative_humidity_2m": [35] * 24,
            "surface_pressure": [1010] * 24,
        },
        "daily": {
            "precipitation_sum": [0] * 7,
            "temperature_2m_max": [43] * 7,
            "temperature_2m_min": [27] * 7,
            "windspeed_10m_max": [12] * 7,
        },
    }

    result = _score_scan_location(location, forecast, [], [])

    assert result["location_name"] == "Kirandul, Chhattisgarh"
    assert result["risk_score"] < 100
    assert result["overall_risk"] in {"LOW", "MEDIUM", "HIGH"}
    assert set(result["hazards"]) == {
        "flood", "landslide", "cyclone", "heatwave",
        "drought", "earthquake", "volcano",
    }


def test_popup_includes_hazard_badges_and_escaped_advisory():
    prediction = {
        "location_name": "Kirandul, Chhattisgarh",
        "overall_risk": "HIGH",
        "risk_score": 93.1,
        "hazard_scores": {"landslide": 97, "cyclone": 99, "flood": 48},
        "hazards": {
            "landslide": {"probability_pct": 97, "actions": ["<Move to safer ground>"]},
            "cyclone": {"probability_pct": 99, "actions": []},
            "flood": {"probability_pct": 48, "actions": []},
        },
    }

    popup = _popup_html(prediction)

    assert "Kirandul, Chhattisgarh" in popup
    assert "HIGH · 93.1" in popup
    assert "Landslide: 97%" in popup
    assert "Cyclone: 99%" in popup
    assert "&lt;Move to safer ground&gt;" in popup


def test_india_live_alerts_only_keeps_elevated_in_bounds_india_events():
    from ui.india_map import _india_live_alerts

    events = [
        {"country": "India", "alert_level": "Red", "lat": 18.6, "lon": 81.2},
        {"country": "India", "alert_level": "Green", "lat": 19.0, "lon": 82.0},
        {"country": "Nepal", "alert_level": "Red", "lat": 27.7, "lon": 85.3},
        {"country": "India", "alert_level": "Orange", "lat": 40.0, "lon": 80.0},
        {"country": "India", "alert_level": "Red", "lat": "bad", "lon": 81.2},
    ]

    assert _india_live_alerts(events) == [events[0]]


def test_search_runs_local_analysis_and_stores_prediction(monkeypatch, analysis_data):
    from ui import india_map

    class SessionState(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__

    class SpinnerContext:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    analysis_data.update({
        "country": "India",
        "district": "Kirandul",
        "state": "Chhattisgarh",
        "lat": 18.63,
        "lon": 81.25,
        "risk_score": 93.1,
        "overall_risk": "HIGH",
        "hazard_scores": {"landslide": 97},
    })
    state = SessionState(india_hazard_predictions=[])
    monkeypatch.setattr(india_map.st, "session_state", state)
    monkeypatch.setattr(
        india_map,
        "run_analysis",
        lambda place, state, country: analysis_data if (place, state, country) == (
            "Kirandul", "Chhattisgarh", "India",
        ) else None,
    )
    monkeypatch.setattr(india_map.st, "spinner", lambda *_args, **_kwargs: SpinnerContext())
    monkeypatch.setattr(india_map.st, "success", lambda *_args, **_kwargs: None)

    india_map._analyze_searched_place(" Kirandul, Chhattisgarh ")

    assert state.analysis is analysis_data
    assert state.india_hazard_predictions[0]["location_name"] == "Kirandul, Chhattisgarh"
    assert state.india_hazard_predictions[0]["overall_risk"] == "HIGH"


def test_regional_map_centers_on_latest_prediction_and_renders_circle(monkeypatch):
    folium = pytest.importorskip("folium")
    streamlit_folium = pytest.importorskip("streamlit_folium")
    from ui import india_map

    captured = {}
    monkeypatch.setattr(
        streamlit_folium,
        "st_folium",
        lambda map_object, **kwargs: captured.update(map=map_object, kwargs=kwargs),
    )
    monkeypatch.setattr(india_map.st, "caption", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(india_map.st, "markdown", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(india_map.st, "info", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(india_map.st, "warning", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(india_map.st, "success", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(india_map.st, "button", lambda *_args, **_kwargs: False)
    monkeypatch.setattr(india_map.st, "text_input", lambda *_args, **_kwargs: "")
    monkeypatch.setattr(
        india_map.st, "form_submit_button", lambda *_args, **_kwargs: False
    )
    monkeypatch.setattr(
        india_map.st, "selectbox", lambda _label, options, **_kwargs: options[0]
    )
    monkeypatch.setattr(india_map.st, "spinner", lambda *_args, **_kwargs: _FormContext())
    monkeypatch.setattr(india_map.st, "form", lambda *_args, **_kwargs: _FormContext())
    scan_location = {
        "lat": 20.0, "lon": 83.0, "location_name": "Raipur, Chhattisgarh",
        "district": "Raipur", "state": "Chhattisgarh",
        "overall_risk": "MEDIUM", "risk_score": 55.0,
        "hazard_scores": {"heatwave": 55},
        "hazards": {
            "heatwave": {"probability_pct": 55, "actions": ["Stay hydrated."]},
        },
        "radius": 25000,
    }
    monkeypatch.setattr(
        india_map, "get_india_risk_scan", lambda: ([scan_location], None)
    )
    monkeypatch.setattr(
        india_map,
        "get_cached_global_danger_feed",
        lambda: ([{
            "country": "India", "alert_level": "Red", "lat": 19.0, "lon": 82.0,
            "hazard": "Flood", "title": "India flood alert", "radius": 50000,
        }], None),
    )

    prediction = {
        "lat": 18.63, "lon": 81.25, "location_name": "Kirandul, Chhattisgarh",
        "overall_risk": "HIGH", "risk_score": 93.1,
        "hazard_scores": {}, "hazards": {}, "revision": 2,
    }

    india_map.render_india_hazard_map([prediction])

    map_object = captured["map"]
    assert map_object.location == [18.63, 81.25]
    assert any(isinstance(layer, folium.Circle) for layer in map_object._children.values())
    assert sum(isinstance(layer, folium.Circle) for layer in map_object._children.values()) == 3
    marker_locations = [
        layer.location for layer in map_object._children.values()
        if isinstance(layer, folium.Marker)
    ]
    assert [18.63, 81.25] in marker_locations
    assert [19.0, 82.0] in marker_locations
    assert [20.0, 83.0] in marker_locations
    assert captured["kwargs"]["height"] == 620
    assert captured["kwargs"]["key"].endswith("_2_1_550")


class _FormContext:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

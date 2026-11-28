from analysis import engine, seismic, weather


def _hazard(level="NONE", probability=0, confidence=60):
    return {
        "level": level,
        "probability_pct": probability,
        "confidence_pct": confidence,
        "expected_window": "not expected",
        "reasons": [],
        "actions": [],
    }


def _earthquake(place="nearby", magnitude=6.2, lon=77.0, lat=12.0):
    return {
        "geometry": {"coordinates": [lon, lat]},
        "properties": {"place": place, "mag": magnitude},
    }


def test_climatic_zone_boundaries():
    assert weather.get_global_climatic_zone(66, 0)[0] == "Polar Region"
    assert weather.get_global_climatic_zone(-35, 0)[0] == "Temperate Region"
    assert weather.get_global_climatic_zone(23, 0)[0] == "Subtropical Region"
    assert weather.get_global_climatic_zone(0, 0)[0] == "Equatorial Region"


def test_hazard_result_clamps_values_and_keeps_explanation():
    result = weather.hazard_result("HIGH", 121.7, 20, ["rain"], "soon", ["evacuate"])

    assert result == {
        "level": "HIGH",
        "probability_pct": 99,
        "confidence_pct": 30,
        "reasons": ["rain"],
        "expected_window": "soon",
        "actions": ["evacuate"],
    }


def test_flood_predictor_uses_recent_and_forecast_rainfall():
    result = weather.predict_flood(40, {"precipitation_sum": [20, 15, 10]}, None)

    assert result["level"] == "MEDIUM"
    assert result["probability_pct"] <= 99
    assert any("45 mm forecast" in reason for reason in result["reasons"])


def test_bayesian_flood_predictor_handles_missing_historical_data():
    result = weather.bayesian_flood_prediction(0, 0, {}, None)

    assert result["level"] in {"NONE", "LOW", "MEDIUM", "HIGH"}
    assert 0 <= result["probability_pct"] <= 99


def test_bayesian_flood_predictor_includes_river_discharge_evidence():
    result = weather.bayesian_flood_prediction(
        10,
        25,
        {"precipitation_sum": [30, 20, 15]},
        None,
        {"past": [10, 10, 10], "forecast": [100]},
    )

    assert any("River discharge forecast to surge" in reason for reason in result["reasons"])


def test_drought_without_baseline_is_capped_at_low():
    result = weather.predict_drought(
        {"precipitation_sum": [0, 0, 0, 0, 0, 0, 0]},
        None,
    )

    assert result["level"] == "LOW"
    assert any("capped at low" in reason for reason in result["reasons"])


def test_drought_with_dry_month_can_escalate():
    result = weather.predict_drought(
        {"precipitation_sum": [0, 0, 0, 0, 0, 0, 0]},
        {"total_30d_mm": 0},
    )

    assert result["level"] == "HIGH"
    assert any("critically below" in reason for reason in result["reasons"])


def test_landslide_prediction_responds_to_steep_saturated_terrain():
    result = weather.predict_landslide(
        {"precipitation_sum": [40, 30, 20]},
        {"total_30d_mm": 200},
        {"gradient_m_per_km": 50},
    )

    assert result["level"] == "HIGH"
    assert any("terrain gradient" in reason for reason in result["reasons"])
    assert any("already saturated" in reason for reason in result["reasons"])


def test_heatwave_threshold_depends_on_climate_zone():
    tropical = weather.predict_heatwave(
        {}, {"temperature_2m_max": [37, 38, 39]}, "Equatorial Region"
    )
    temperate = weather.predict_heatwave(
        {}, {"temperature_2m_max": [37, 38, 39]}, "Temperate Region"
    )

    assert tropical["level"] == "MEDIUM"
    assert temperate["level"] == "HIGH"


def test_storm_predictor_detects_multiple_severe_signals():
    result = weather.predict_storm_cyclone(
        {"windspeed": 90},
        {"surface_pressure": [980], "relative_humidity_2m": [90] * 6},
        {"windspeed_10m_max": [120, 110]},
    )

    assert result["level"] == "HIGH"
    assert any("low surface pressure" in reason for reason in result["reasons"])


def test_earthquake_threshold_prediction_ignores_distant_events():
    level, best, detail = seismic.predict_earthquake_activity(
        [_earthquake(), _earthquake("far away", 8, lon=120, lat=40)],
        12,
        77,
    )

    assert level == "HIGH"
    assert best == ("nearby", 6.2)
    assert detail["level"] == "HIGH"


def test_earthquake_models_return_safe_defaults_for_empty_feed():
    threshold_level, best, threshold_detail = seismic.predict_earthquake_activity([], 12, 77)
    bayesian_level, bayesian_best, bayesian_detail = seismic.bayesian_earthquake_prediction([], 12, 77)

    assert (threshold_level, best, threshold_detail["level"]) == ("NONE", None, "NONE")
    assert (bayesian_level, bayesian_best, bayesian_detail["level"]) == ("NONE", None, "NONE")


def test_volcano_models_detect_activity():
    event = _earthquake("Mount Example volcano", 4.0)

    threshold_level, threshold_detail = seismic.predict_volcano_activity([event], [event])
    bayesian_level, bayesian_detail = seismic.bayesian_volcano_prediction([event], [event], 12, 77)

    assert threshold_level == bayesian_level == "HIGH"
    assert threshold_detail["level"] in {"LOW", "MEDIUM", "HIGH"}
    assert bayesian_detail["level"] in {"LOW", "MEDIUM", "HIGH"}


def test_country_risk_scores_aggregate_magnitudes_by_country():
    scores = seismic.get_country_risk_scores([
        _earthquake("event, India", 4.5),
        _earthquake("another, India", 2.0),
        _earthquake("unspecified", 1.0),
    ])

    assert scores == {"India": 6.5, "Unknown": 1.0}


def test_alerts_include_only_medium_and_high_and_sort_high_first():
    details = {
        "flood": _hazard("MEDIUM", 50),
        "earthquake": _hazard("HIGH", 80),
        "drought": _hazard("LOW", 20),
    }

    alerts = engine.build_early_warning_alerts(details)

    assert [alert["level"] for alert in alerts] == ["HIGH", "MEDIUM"]
    assert alerts[0]["hazard"] == "Earthquake"


def test_composite_risk_clamps_scores_and_normalizes_weights():
    result = engine.calculate_composite_risk({
        "flood": _hazard("HIGH", 100, 100),
        "earthquake": _hazard("LOW", 5, 50),
    })
    level, score, scores, drivers, weights = result

    assert level == "HIGH"
    assert score == 99.0
    assert scores == {"flood": 99.0, "earthquake": 15.0}
    assert drivers == ["Flood"]
    assert round(sum(weights.values()), 10) == 1


def test_composite_risk_empty_input_is_safe():
    assert engine.calculate_composite_risk({}) == (
        "LOW", 0.0, {}, ["No elevated hazards"], {},
    )


def test_dynamic_model_selects_highest_confidence_and_copies_result():
    selected = engine._select_dynamic_model([
        ("threshold", _hazard("LOW", 25, 60)),
        ("bayesian", _hazard("MEDIUM", 50, 80)),
    ])

    assert selected["level"] == "MEDIUM"
    assert selected["selected_model"] == "bayesian"
    assert "selected_model" not in _hazard("MEDIUM", 50, 80)


def test_response_hazards_include_all_high_risks_and_medium_flood_or_earthquake():
    hazard_names = ("flood", "landslide", "cyclone", "heatwave", "drought", "earthquake", "volcano")
    for name in hazard_names:
        hazard_details = {hazard_name: _hazard() for hazard_name in hazard_names}
        hazard_details[name] = _hazard("HIGH")
        assert set(engine.get_response_hazards(hazard_details)) == {name}

    hazard_details = {name: _hazard() for name in hazard_names}
    hazard_details["flood"] = _hazard("MEDIUM")
    hazard_details["earthquake"] = _hazard("MEDIUM")
    hazard_details["cyclone"] = _hazard("MEDIUM")

    assert set(engine.get_response_hazards(hazard_details)) == {"flood", "earthquake"}


def test_run_analysis_returns_none_for_unresolved_place(monkeypatch):
    monkeypatch.setattr(engine, "get_coordinates", lambda *args: (None, None, None, None, None))

    assert engine.run_analysis("not found") is None


def test_run_analysis_returns_consistent_result_without_live_requests(monkeypatch):
    monkeypatch.setattr(
        engine, "get_coordinates",
        lambda *args: (12.3, 77.6, "Mysuru", "Karnataka", "India"),
    )
    monkeypatch.setattr(engine, "get_global_climatic_zone", lambda *args: ("Tropical", ["Flood"]))

    class Response:
        status_code = 200
        ok = True

        def json(self):
            return {
                "current_weather": {"temperature": 29, "windspeed": 12},
                "hourly": {"precipitation": [0.1, 0.6, 1.2, 0.2, 0, 0.1] + [0] * 20,
                           "temperature_2m": list(range(30))},
                "daily": {"precipitation_sum": [0, 0, 0]},
            }

    monkeypatch.setattr(engine.requests, "get", lambda *args, **kwargs: Response())

    def fail_persistence(**kwargs):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(
        engine,
        "persist_api_fetch",
        fail_persistence,
    )
    monkeypatch.setattr(engine, "fetch_historical_rainfall", lambda *args: None)
    monkeypatch.setattr(engine, "fetch_elevation_profile", lambda *args: None)
    monkeypatch.setattr(engine, "fetch_river_discharge", lambda *args: None)
    monkeypatch.setattr(engine, "get_earthquakes", lambda: [])
    monkeypatch.setattr(engine, "get_volcano_alerts", lambda: [])
    monkeypatch.setattr(engine, "bayesian_earthquake_prediction", lambda *args: ("NONE", None, _hazard()))
    monkeypatch.setattr(engine, "predict_earthquake_activity", lambda *args: ("NONE", None, _hazard()))
    monkeypatch.setattr(engine, "bayesian_volcano_prediction", lambda *args: ("NONE", _hazard()))
    monkeypatch.setattr(engine, "predict_volcano_activity", lambda *args: ("NONE", _hazard()))
    monkeypatch.setattr(engine, "bayesian_flood_prediction", lambda *args: _hazard())
    monkeypatch.setattr(engine, "predict_flood", lambda *args: _hazard())
    monkeypatch.setattr(engine, "predict_landslide", lambda *args: _hazard())
    monkeypatch.setattr(engine, "predict_storm_cyclone", lambda *args: _hazard())
    monkeypatch.setattr(engine, "predict_heatwave", lambda *args: _hazard())
    monkeypatch.setattr(engine, "predict_drought", lambda *args: _hazard())

    result = engine.run_analysis("Mysuru", "Karnataka", "India")

    assert result["place_query"] == "Mysuru"
    assert result["rainfall"] == 1.2
    assert result["is_raining"] is True
    assert len(result["rain_24h"]) == len(result["temp_24h"]) == 24
    assert result["overall_risk"] == "LOW"
    assert result["mas_active"] is False
    assert result["response_hazards"] == {}
    assert result["hospitals"] == []
    assert result["shelters"] == []
    assert result["food_places"] == []
    assert "Mysuru, Karnataka, India" in result["report_text"]


def test_open_meteo_forecast_logs_success_and_returns_payload(monkeypatch):
    payload = {"current_weather": {"temperature": 25}}
    logged = {}

    class Response:
        status_code = 200
        ok = True

        def json(self):
            return payload

    monkeypatch.setattr(engine.requests, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(engine, "persist_api_fetch", lambda **kwargs: logged.update(kwargs))

    result = engine._fetch_open_meteo_forecast("https://weather.test/forecast")

    assert result == payload
    assert logged["source_name"] == "Open-Meteo"
    assert logged["endpoint_name"] == "forecast"
    assert logged["status"] == "SUCCESS"
    assert logged["http_status_code"] == 200
    assert logged["records_received"] == 1
    assert logged["raw_response"] == payload
    assert logged["requested_at"] <= logged["completed_at"]


def test_open_meteo_forecast_logs_http_failure_and_keeps_json(monkeypatch):
    payload = {"error": True, "reason": "service unavailable"}
    logged = {}

    class Response:
        status_code = 503
        ok = False

        def json(self):
            return payload

    monkeypatch.setattr(engine.requests, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(engine, "persist_api_fetch", lambda **kwargs: logged.update(kwargs))

    result = engine._fetch_open_meteo_forecast("https://weather.test/forecast")

    assert result == payload
    assert logged["status"] == "FAILED"
    assert logged["http_status_code"] == 503
    assert logged["error_message"] == "HTTP request failed with status 503"
    assert logged["raw_response"] == payload


def test_open_meteo_forecast_logs_network_failure_and_returns_empty_data(monkeypatch):
    logged = {}

    def fail_request(*args, **kwargs):
        raise engine.requests.exceptions.ConnectionError("private request detail")

    monkeypatch.setattr(engine.requests, "get", fail_request)
    monkeypatch.setattr(engine, "persist_api_fetch", lambda **kwargs: logged.update(kwargs))

    result = engine._fetch_open_meteo_forecast("https://weather.test/forecast")

    assert result == {}
    assert logged["status"] == "FAILED"
    assert logged["http_status_code"] is None
    assert logged["records_received"] == 0
    assert logged["error_message"] == "Request failed: ConnectionError"
    assert logged["raw_response"] is None

from outputs import pdf_report, voice
from ui import components


def test_spoken_country_alias_normalization():
    assert voice._canonical_country_and_continent("United States of America") == (
        "United States", "North America",
    )
    assert voice._canonical_country_and_continent("not a country") == (
        "not a country", None,
    )


def test_spoken_location_returns_region_hierarchy_from_mock_geocoder(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return [{"address": {
                "country": "India", "state": "Karnataka",
                "state_district": "Mysuru",
            }}]

    monkeypatch.setattr(voice.requests, "get", lambda *args, **kwargs: Response())

    assert voice.resolve_spoken_location("Mysuru, Karnataka") == {
        "continent": "Asia", "country": "India",
        "state": "Karnataka", "district": "Mysuru",
    }


def test_recommendations_adapt_to_risk_and_mobilization(analysis_data):
    analysis_data["flood_risk"] = "NONE"
    recommendations = voice.get_recommendation_bullets(analysis_data)
    assert any("No immediate action" in item for item in recommendations)
    assert any("emergency kit" in item.lower() for item in recommendations)

    analysis_data.update({
        "earthquake_risk": "HIGH", "best_eq": ("Mysuru", 6.2),
        "mas_active": True, "safe_path": ["Start", "SafeZone"],
        "hospitals": [{"name": "City Hospital", "distance_km": 2.5}],
    })
    recommendations = voice.get_recommendation_bullets(analysis_data)
    assert any("magnitude 6.2" in item for item in recommendations)
    assert any("City Hospital" in item for item in recommendations)
    assert any("Start, then SafeZone" in item for item in recommendations)


def test_audio_narrative_and_speech_sanitization(analysis_data):
    narrative = voice.build_audio_narrative(analysis_data)

    assert "Mysuru, Karnataka, India" in narrative
    assert "no significant recent earthquake" in narrative.lower()
    assert voice._sanitize_for_speech(" **Risk** <b>HIGH</b> \n level ") == "Risk HIGH level"


def test_translation_returns_original_english_text_unchanged():
    assert voice._translate_audio_narrative("Keep safe.", "en") == "Keep safe."


def test_ui_formatters_clamp_values_and_hide_simulation_suffix():
    assert "dp-badge-high" in components._dp_badge_html("HIGH")
    assert "width:100%;" in components._dp_bar_html("Risk", 150, "high")
    assert components._resource_display_name("Mysuru Hospital (2)") == "Mysuru Hospital"
    assert "width:0%;" in components._capacity_bar_html("Beds", 0, 0)


def test_pdf_escape_and_risk_style_helpers():
    assert pdf_report._esc("<Mysuru & Co>") == "&lt;Mysuru &amp; Co&gt;"
    assert pdf_report._risk_color("HIGH") == pdf_report.RISK_COLOR_MAP["HIGH"]
    assert pdf_report._risk_text_color("MEDIUM") == pdf_report.RISK_TEXT_COLOR_MAP["MEDIUM"]


def test_pdf_generation_writes_to_current_directory_and_returns_bytes(
    analysis_data, monkeypatch, tmp_path,
):
    analysis_data.update({
        "lat": 12.3, "lon": 77.6, "current_date": "16 October 2026",
        "current_time": "10:00 AM", "zone": "Tropical Region",
        "disasters": ["Floods"], "rain_24h": [], "temp_24h": [],
        "flood_detail": {"level": "LOW", "probability_pct": 20, "confidence_pct": 60,
                         "expected_window": "later", "reasons": [], "actions": []},
        "landslide_detail": {"level": "NONE", "probability_pct": 0, "confidence_pct": 60,
                             "expected_window": "never", "reasons": [], "actions": []},
        "cyclone_detail": {"level": "NONE", "probability_pct": 0, "confidence_pct": 60,
                           "expected_window": "never", "reasons": [], "actions": []},
        "heatwave_detail": {"level": "NONE", "probability_pct": 0, "confidence_pct": 60,
                            "expected_window": "never", "reasons": [], "actions": []},
        "drought_detail": {"level": "NONE", "probability_pct": 0, "confidence_pct": 60,
                           "expected_window": "never", "reasons": [], "actions": []},
        "earthquake_detail": {"level": "NONE", "probability_pct": 0, "confidence_pct": 60,
                              "expected_window": "never", "reasons": [], "actions": []},
        "volcano_detail": {"level": "NONE", "probability_pct": 0, "confidence_pct": 60,
                           "expected_window": "never", "reasons": [], "actions": []},
        "hazard_scores": {}, "overall_drivers": [], "adaptive_weights": {},
        "rainfall": 3.5, "temperature": 29, "windspeed": 12,
        "flood_prediction": "LOW", "earthquake_prediction": "NONE",
        "volcano_prediction": "NONE", "earthquake_risk": "NONE",
        "volcano_risk": "NONE", "historical_rainfall": None,
        "elevation_profile": None, "daily_forecast": {},
        "hospitals": [], "hospital_error": None, "food_places": [],
        "food_error": None, "ambulance_info": [], "hospital_routes": [],
        "shelters": [], "police_stations": [], "fire_stations": [],
        "blood_banks": [], "ambulance_stations": [], "ngos": [],
        "rescue_teams": [], "community_kitchens": [], "safe_path": [],
        "evacuation_url": "https://example.test/route",
    })
    monkeypatch.chdir(tmp_path)

    pdf_bytes = pdf_report.create_pdf(analysis_data)

    assert pdf_bytes.startswith(b"%PDF")
    assert (tmp_path / "report.pdf").exists()

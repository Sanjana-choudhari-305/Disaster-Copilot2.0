from utils import geo


def test_haversine_and_radius_boundary():
    assert geo.haversine_km(0, 0, 0, 0) == 0
    one_degree = geo.haversine_km(0, 0, 0, 1)
    assert 111 <= one_degree <= 112
    assert geo.is_near(0, 0, 0, 1, threshold_km=112)
    assert not geo.is_near(0, 0, 0, 1, threshold_km=100)


def test_coordinate_resolution_prefers_selected_regions(monkeypatch):
    class Response:
        def json(self):
            return {"results": [
                {"name": "Springfield", "admin1": "Other", "country": "United States",
                 "latitude": 1, "longitude": 2},
                {"name": "Springfield", "admin1": "Illinois", "country": "United States",
                 "latitude": 3, "longitude": 4},
            ]}

    monkeypatch.setattr(geo.requests, "get", lambda *args, **kwargs: Response())

    assert geo.get_coordinates("Springfield", "Illinois", "United States") == (
        3, 4, "Springfield", "Illinois", "United States",
    )


def test_coordinate_resolution_returns_empty_for_no_matches(monkeypatch):
    class Response:
        def json(self):
            return {}

    monkeypatch.setattr(geo.requests, "get", lambda *args, **kwargs: Response())

    assert geo.get_coordinates("Nowhere") == (None, None, None, None, None)


def test_country_and_district_fallbacks_remain_available(monkeypatch):
    monkeypatch.setattr(
        geo.requests, "post",
        lambda *args, **kwargs: (_ for _ in ()).throw(geo.requests.ConnectionError()),
    )

    assert "Karnataka" in geo.get_states_for_country("India")
    assert "Mysuru" in geo.get_districts_for_state("India", "Karnataka")

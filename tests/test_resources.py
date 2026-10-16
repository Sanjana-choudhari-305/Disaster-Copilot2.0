from resources import discovery, estimates, routing


def test_dijkstra_uses_lowest_cost_route():
    graph = {
        "Start": [("Safe", 3), ("Danger", 1)],
        "Danger": [("Goal", 10)],
        "Safe": [("Goal", 4)],
        "Goal": [],
    }

    assert routing.dijkstra(graph, "Start", "Goal") == ["Start", "Safe", "Goal"]


def test_dijkstra_returns_start_when_destination_unreachable():
    assert routing.dijkstra({"Start": [], "Goal": []}, "Start", "Goal") == ["Start"]


def test_osm_classification_maps_expected_resource_categories():
    assert discovery._classify_osm_element({"amenity": "clinic"}) == "hospital"
    assert discovery._classify_osm_element({"shop": "supermarket"}) == "food"
    assert discovery._classify_osm_element({"emergency": "assembly_point"}) == "shelter"
    assert discovery._classify_osm_element({"amenity": "fire_station"}) == "fire_station"
    assert discovery._classify_osm_element({"amenity": "unknown"}) is None


def test_address_contact_and_coordinate_normalization():
    assert discovery._format_address({
        "addr:housenumber": "10", "addr:street": "Main St", "addr:city": "Mysuru",
    }) == "10, Main St, Mysuru"
    assert discovery._format_address({}) is None
    assert discovery._format_contact({"phone": "123"}) == "123"
    assert discovery._element_coords({"center": {"lat": 12, "lon": 77}}) == (12, 77)
    assert discovery._element_coords({}) == (None, None)


def test_fetch_live_resources_normalizes_and_sorts_records(monkeypatch):
    monkeypatch.setattr(discovery, "_run_overpass_query", lambda query: [
        {"tags": {"amenity": "hospital", "name": "Far Hospital"},
         "lat": 13, "lon": 77},
        {"tags": {"amenity": "hospital", "name": "Near Hospital"},
         "lat": 12.01, "lon": 77},
        {"tags": {"amenity": "unknown"}, "lat": 12, "lon": 77},
        {"tags": {"amenity": "hospital"}, "center": {}},
    ])

    buckets, error = discovery.fetch_all_live_resources(12, 77)

    assert error is None
    assert [resource["name"] for resource in buckets["hospital"]] == [
        "Near Hospital", "Far Hospital",
    ]
    assert buckets["hospital"][0]["source"] == "live"


def test_fetch_live_resources_returns_fallback_error_for_timeout(monkeypatch):
    discovery.fetch_all_live_resources.clear()
    monkeypatch.setattr(
        discovery, "_run_overpass_query",
        lambda query: (_ for _ in ()).throw(discovery.requests.Timeout()),
    )

    assert discovery.fetch_all_live_resources(12, 77) == (
        {}, "Live resource data request timed out.",
    )


def test_estimated_metrics_fill_missing_values_but_preserve_live_metrics():
    items = [
        {"name": "Hospital A", "distance_km": 3},
        {"name": "Hospital B", "distance_km": 4, "occupancy_pct": 42,
         "travel_time_min": 7, "source": "live"},
    ]

    results = estimates.attach_estimated_metrics(items, "hospital", "HIGH")

    assert results is items
    assert results[0]["source"] == "live"
    assert 65 <= results[0]["occupancy_pct"] <= 98
    assert results[0]["capacity"] >= results[0]["beds_available"] >= 0
    assert results[1]["occupancy_pct"] == 42
    assert results[1]["travel_time_min"] == 7


def test_generated_resources_are_estimated_and_inside_expected_radius():
    resource = estimates.generate_simulated_resource(
        "hospital", 12, 77, "Mysuru", "MEDIUM", 1,
    )

    assert resource["source"] == "estimated"
    assert resource["type"] == "Hospital"
    assert resource["distance_km"] <= 15.5
    assert resource["travel_time_min"] >= 1
    assert 40 <= resource["occupancy_pct"] <= 75


def test_augment_resources_pads_sorts_and_disambiguates_names(monkeypatch):
    monkeypatch.setattr(
        estimates, "generate_simulated_resource",
        lambda category, lat, lon, district, severity, index: {
            "name": f"Same Hospital ({index})", "distance_km": 10 - index,
            "source": "estimated",
        },
    )
    live = [{"name": "Same Hospital", "distance_km": 5, "source": "live"}]

    results = estimates.augment_with_simulated(
        live, "hospital", 12, 77, "Mysuru", "LOW", min_count=3,
    )

    assert len(results) == 3
    assert [resource["distance_km"] for resource in results] == [5, 8, 9]
    assert len({resource["name"] for resource in results}) == 3


def test_ambulance_data_is_capped_at_three_hospitals():
    data = estimates.generate_ambulance_data([{"name": str(i)} for i in range(5)])

    assert len(data) == 3
    assert all(2 <= item["total"] <= 10 for item in data)
    assert all(1 <= item["dispatched"] <= item["total"] for item in data)

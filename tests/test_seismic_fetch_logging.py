import requests
import pytest

from analysis import seismic


@pytest.fixture(autouse=True)
def clear_feed_caches():
    seismic.get_earthquakes.clear()
    seismic.get_global_danger_locations.clear()
    seismic.get_cached_global_danger_feed.clear()
    yield
    seismic.get_earthquakes.clear()
    seismic.get_global_danger_locations.clear()
    seismic.get_cached_global_danger_feed.clear()


@pytest.fixture
def fetch_logs(monkeypatch):
    entries = []

    def persist(**kwargs):
        entries.append(kwargs)

    monkeypatch.setattr(seismic, "persist_api_fetch", persist)
    return entries


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.ok = status_code < 400

    def json(self):
        return self.payload

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def _usgs_payload():
    return {
        "features": [
            {"id": "usgs-1", "properties": {"place": "Example", "mag": 3.2}},
            {"id": "usgs-2", "properties": {"place": "Example 2", "mag": 4.1}},
        ]
    }


def _gdacs_payload():
    return {
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "eventtype": "FL",
                    "alertlevel": "Orange",
                    "title": "Flood warning",
                    "country": "Example",
                },
                "geometry": {"type": "Point", "coordinates": [77.5, 12.9]},
            }
        ]
    }


def test_get_earthquakes_logs_success_and_returns_feature_list(
    monkeypatch, fetch_logs
):
    payload = _usgs_payload()
    request_calls = []
    monkeypatch.setattr(
        seismic.requests,
        "get",
        lambda *args, **kwargs: (
            request_calls.append((args, kwargs)) or FakeResponse(payload)
        ),
    )

    result = seismic.get_earthquakes()

    assert result == payload["features"]
    assert len(request_calls) == 1
    entry = fetch_logs[0]
    assert entry["source_name"] == "USGS"
    assert entry["endpoint_name"] == "earthquakes"
    assert entry["status"] == "SUCCESS"
    assert entry["http_status_code"] == 200
    assert entry["records_received"] == 2
    assert entry["raw_response"] == payload
    assert entry["requested_at"] <= entry["completed_at"]


def test_get_global_danger_locations_logs_raw_gdacs_payload(
    monkeypatch, fetch_logs
):
    payload = _gdacs_payload()
    request_calls = []
    monkeypatch.setattr(
        seismic.requests,
        "get",
        lambda *args, **kwargs: (
            request_calls.append((args, kwargs)) or FakeResponse(payload)
        ),
    )

    result = seismic.get_global_danger_locations()

    assert result == [{
        "event_type": "FL",
        "hazard": "Flood",
        "icon": seismic.GDACS_EVENT_ICONS["FL"],
        "alert_level": "Orange",
        "country": "Example",
        "title": "Flood warning",
        "description": "",
        "severity": "Not reported",
        "updated": "",
        "lat": 12.9,
        "lon": 77.5,
        "web_link": None,
        "color": seismic.GDACS_ALERT_COLORS["Orange"],
        "radius": 170000,
    }]
    assert len(request_calls) == 1
    entry = fetch_logs[0]
    assert entry["source_name"] == "GDACS"
    assert entry["endpoint_name"] == "global_danger_feed"
    assert entry["status"] == "SUCCESS"
    assert entry["http_status_code"] == 200
    assert entry["records_received"] == 1
    assert entry["raw_response"] == payload


def test_get_earthquakes_logs_http_failure_without_changing_return(
    monkeypatch, fetch_logs
):
    payload = _usgs_payload()
    monkeypatch.setattr(
        seismic.requests, "get", lambda *args, **kwargs: FakeResponse(payload, 503)
    )

    result = seismic.get_earthquakes()

    assert result == payload["features"]
    assert fetch_logs[0]["status"] == "FAILED"
    assert fetch_logs[0]["http_status_code"] == 503
    assert fetch_logs[0]["records_received"] == 2
    assert fetch_logs[0]["raw_response"] == payload
    assert fetch_logs[0]["error_message"] == "HTTP request failed with status 503"


def test_gdacs_http_failure_is_logged_and_wrapper_shape_is_unchanged(
    monkeypatch, fetch_logs
):
    payload = _gdacs_payload()
    monkeypatch.setattr(
        seismic.requests, "get", lambda *args, **kwargs: FakeResponse(payload, 503)
    )
    monkeypatch.setattr(seismic, "log_error", lambda *args, **kwargs: None)

    result = seismic.get_cached_global_danger_feed()

    assert result == ([], "The global danger feed is temporarily unavailable.")
    assert fetch_logs[0]["status"] == "FAILED"
    assert fetch_logs[0]["http_status_code"] == 503
    assert fetch_logs[0]["records_received"] == 1
    assert fetch_logs[0]["raw_response"] == payload


def test_usgs_network_failure_is_logged_then_reraised(monkeypatch, fetch_logs):
    def fail_request(*args, **kwargs):
        raise requests.ConnectionError("private request details")

    monkeypatch.setattr(seismic.requests, "get", fail_request)

    with pytest.raises(requests.ConnectionError, match="private request details"):
        seismic.get_earthquakes()

    assert fetch_logs[0]["status"] == "FAILED"
    assert fetch_logs[0]["http_status_code"] is None
    assert fetch_logs[0]["records_received"] == 0
    assert fetch_logs[0]["raw_response"] is None
    assert fetch_logs[0]["error_message"] == "Request failed: ConnectionError"


def test_gdacs_network_failure_keeps_wrapper_return_structure(
    monkeypatch, fetch_logs
):
    def fail_request(*args, **kwargs):
        raise requests.Timeout("private request details")

    monkeypatch.setattr(seismic.requests, "get", fail_request)
    monkeypatch.setattr(seismic, "log_error", lambda *args, **kwargs: None)

    result = seismic.get_cached_global_danger_feed()

    assert result == ([], "The global danger feed is temporarily unavailable.")
    assert fetch_logs[0]["status"] == "FAILED"
    assert fetch_logs[0]["http_status_code"] is None
    assert fetch_logs[0]["error_message"] == "Request failed: Timeout"


def test_cached_usgs_and_gdacs_calls_do_not_create_duplicate_logs(
    monkeypatch, fetch_logs
):
    usgs_calls = []
    gdacs_calls = []
    monkeypatch.setattr(
        seismic.requests,
        "get",
        lambda url, **kwargs: (
            usgs_calls.append(url) or FakeResponse(_usgs_payload())
            if url == seismic.USGS_EARTHQUAKE_URL
            else gdacs_calls.append(url) or FakeResponse(_gdacs_payload())
        ),
    )

    first_earthquake_result = seismic.get_earthquakes()
    assert seismic.get_earthquakes() == first_earthquake_result
    seismic.get_volcano_alerts()
    seismic.get_volcano_alerts()
    first_gdacs_result = seismic.get_global_danger_locations()
    assert seismic.get_global_danger_locations() == first_gdacs_result

    assert len(usgs_calls) == 1
    assert len(gdacs_calls) == 1
    assert [entry["source_name"] for entry in fetch_logs] == ["USGS", "GDACS"]


def test_database_logging_failures_do_not_interrupt_feeds(monkeypatch):
    def fail_persist(**kwargs):
        raise RuntimeError("database failure with private details")

    monkeypatch.setattr(seismic, "persist_api_fetch", fail_persist)
    monkeypatch.setattr(
        seismic.requests, "get",
        lambda *args, **kwargs: FakeResponse(_usgs_payload()),
    )
    assert seismic.get_earthquakes() == _usgs_payload()["features"]

    seismic.get_global_danger_locations.clear()
    monkeypatch.setattr(
        seismic.requests, "get",
        lambda *args, **kwargs: FakeResponse(_gdacs_payload()),
    )
    assert len(seismic.get_global_danger_locations()) == 1

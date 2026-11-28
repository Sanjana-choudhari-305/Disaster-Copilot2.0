from datetime import datetime, timezone

from psycopg.types.json import Jsonb
import pytest

from db import fetch_logs


def test_persist_api_fetch_looks_up_source_and_stores_json(monkeypatch):
    calls = []

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query, parameters):
            calls.append((query, parameters))
            if query.startswith("SELECT"):
                return FakeResult((17,))
            return FakeResult((42,))

    class FakeResult:
        def __init__(self, row):
            self.row = row

        def fetchone(self):
            return self.row

    monkeypatch.setattr(fetch_logs, "get_connection", FakeConnection)
    requested_at = datetime(2026, 11, 27, 8, 0, tzinfo=timezone.utc)
    completed_at = datetime(2026, 11, 27, 8, 0, 1, tzinfo=timezone.utc)
    payload = {"current_weather": {"temperature": 23.5}}

    fetch_id = fetch_logs.persist_api_fetch(
        source_name="Open-Meteo",
        endpoint_name="forecast",
        requested_at=requested_at,
        completed_at=completed_at,
        status="SUCCESS",
        http_status_code=200,
        records_received=1,
        error_message=None,
        raw_response=payload,
    )

    assert fetch_id == 42
    source_query, source_parameters = calls[0]
    assert "WHERE source_name = %s" in source_query
    assert source_parameters == ("Open-Meteo",)
    insert_query, insert_parameters = calls[1]
    assert "INSERT INTO data_fetch_logs" in insert_query
    assert "RETURNING fetch_id" in insert_query
    assert insert_parameters[:9] == (
        17,
        None,
        "forecast",
        requested_at,
        completed_at,
        "SUCCESS",
        200,
        1,
        None,
    )
    assert isinstance(insert_parameters[9], Jsonb)
    assert insert_parameters[9].obj == payload


def test_persist_api_fetch_raises_if_source_is_not_seeded(monkeypatch):
    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query, parameters):
            return FakeResult(None)

    class FakeResult:
        def __init__(self, row):
            self.row = row

        def fetchone(self):
            return self.row

    monkeypatch.setattr(fetch_logs, "get_connection", FakeConnection)

    with pytest.raises(LookupError, match="Unknown source"):
        fetch_logs.persist_api_fetch(
            source_name="Unknown source",
            endpoint_name="forecast",
            requested_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            status="FAILED",
            http_status_code=None,
            records_received=0,
            error_message="Request failed",
            raw_response=None,
        )

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from db import connection


def test_get_connection_prefers_database_url(monkeypatch):
    monkeypatch.setattr(connection, "load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("DATABASE_URL", "postgresql://dbuser@dbhost:5433/disaster_copilot")
    monkeypatch.setenv("PGDATABASE", "ignored")
    calls = []
    sentinel = object()

    def fake_connect(conninfo, **kwargs):
        calls.append((conninfo, kwargs))
        return sentinel

    monkeypatch.setattr(connection.psycopg, "connect", fake_connect)

    assert connection.get_connection() is sentinel
    assert calls == [(
        "postgresql://dbuser@dbhost:5433/disaster_copilot",
        {"connect_timeout": 5},
    )]


def test_get_connection_builds_conninfo_from_pg_variables(monkeypatch):
    monkeypatch.setattr(connection, "load_dotenv", lambda **kwargs: None)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("PGDATABASE", "disaster_copilot")
    monkeypatch.setenv("PGUSER", "dbuser")
    monkeypatch.setenv("PGHOST", "dbhost")
    monkeypatch.setenv("PGPORT", "5433")
    monkeypatch.delenv("PGPASSWORD", raising=False)
    calls = []
    monkeypatch.setattr(
        connection.psycopg,
        "connect",
        lambda conninfo, **kwargs: calls.append((conninfo, kwargs)),
    )

    connection.get_connection()

    parameters = conninfo_to_dict(calls[0][0])
    assert parameters == {
        "dbname": "disaster_copilot",
        "user": "dbuser",
        "host": "dbhost",
        "port": "5433",
    }
    assert calls[0][1] == {"connect_timeout": 5}


def test_get_connection_requires_database_and_user(monkeypatch):
    monkeypatch.setattr(connection, "load_dotenv", lambda **kwargs: None)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("PGDATABASE", raising=False)
    monkeypatch.delenv("PGUSER", raising=False)

    with pytest.raises(connection.DatabaseConfigurationError, match="PGDATABASE, PGUSER"):
        connection.get_connection()


def test_get_connection_surfaces_sanitized_connection_error(monkeypatch, caplog):
    monkeypatch.setattr(connection, "load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("DATABASE_URL", "postgresql://dbuser@dbhost/disaster_copilot")

    def fail_connect(*args, **kwargs):
        raise psycopg.OperationalError("database unavailable")

    monkeypatch.setattr(connection.psycopg, "connect", fail_connect)

    with pytest.raises(connection.DatabaseConnectionError) as error:
        connection.get_connection()

    assert isinstance(error.value.__cause__, psycopg.OperationalError)
    assert "database unavailable" not in str(error.value)
    assert "postgresql://" not in caplog.text
    assert "dbhost" not in caplog.text


def test_test_connection_runs_select_and_closes_context(monkeypatch):
    monkeypatch.setattr(connection, "load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("DATABASE_URL", "postgresql://dbuser@dbhost/disaster_copilot")
    calls = []

    class FakeConnection:
        def __enter__(self):
            calls.append("enter")
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            calls.append("exit")

        def execute(self, query):
            calls.append(query)
            return self

        def fetchone(self):
            return (1,)

    monkeypatch.setattr(
        connection.psycopg,
        "connect",
        lambda *args, **kwargs: FakeConnection(),
    )

    assert connection.test_connection() is None
    assert calls == ["enter", "SELECT 1", "exit"]

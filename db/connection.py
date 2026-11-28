"""Lazy PostgreSQL connections backed by psycopg 3."""

import logging
import os

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo

logger = logging.getLogger(__name__)


class DatabaseConfigurationError(RuntimeError):
    """Raised when the required PostgreSQL environment is not configured."""


class DatabaseConnectionError(RuntimeError):
    """Raised when PostgreSQL cannot be reached or checked."""


def _connection_info() -> str:
    load_dotenv(override=False)

    database_url = os.getenv("DATABASE_URL")
    if database_url and database_url.strip():
        return database_url.strip()

    database = os.getenv("PGDATABASE")
    user = os.getenv("PGUSER")
    missing = [
        variable
        for variable, value in (("PGDATABASE", database), ("PGUSER", user))
        if not value
    ]
    if missing:
        raise DatabaseConfigurationError(
            "Set DATABASE_URL or configure the required environment variables: "
            + ", ".join(missing)
        )

    parameters = {"dbname": database, "user": user}
    optional_parameters = {
        "host": "PGHOST",
        "port": "PGPORT",
        "password": "PGPASSWORD",
    }
    parameters.update({
        parameter: value
        for parameter, variable in optional_parameters.items()
        if (value := os.getenv(variable)) is not None
    })
    return make_conninfo(**parameters)


def get_connection() -> psycopg.Connection:
    """Open one connection; use it in a ``with`` block to close it safely."""
    try:
        return psycopg.connect(_connection_info(), connect_timeout=5)
    except psycopg.Error as exc:
        logger.error("PostgreSQL connection failed (%s).", type(exc).__name__)
        raise DatabaseConnectionError(
            "Could not connect to PostgreSQL. Verify the database service and "
            "environment configuration."
        ) from exc


def test_connection() -> None:
    """Verify connectivity with a lightweight query and close the connection."""
    try:
        with get_connection() as connection:
            result = connection.execute("SELECT 1").fetchone()
    except DatabaseConnectionError:
        raise
    except psycopg.Error as exc:
        logger.error("PostgreSQL connectivity check failed (%s).", type(exc).__name__)
        raise DatabaseConnectionError(
            "Connected to PostgreSQL, but the connectivity check failed."
        ) from exc

    if result != (1,):
        raise DatabaseConnectionError(
            "PostgreSQL connectivity check returned an unexpected result."
        )

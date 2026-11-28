"""Persistence helpers for external API fetch logs."""

from datetime import datetime
from typing import Any, Optional

from psycopg.types.json import Jsonb

from db.connection import get_connection


def persist_api_fetch(
    *,
    source_name: str,
    endpoint_name: str,
    requested_at: datetime,
    completed_at: datetime,
    status: str,
    http_status_code: Optional[int],
    records_received: int,
    error_message: Optional[str],
    raw_response: Any,
    location_id: Optional[int] = None,
) -> int:
    """Resolve the source and persist one fetch log in a single transaction."""
    with get_connection() as connection:
        source = connection.execute(
            "SELECT source_id FROM data_sources WHERE source_name = %s",
            (source_name,),
        ).fetchone()
        if source is None:
            raise LookupError(f"Data source is not configured: {source_name}")

        result = connection.execute(
            """
            INSERT INTO data_fetch_logs (
                source_id, location_id, endpoint_name, requested_at, completed_at,
                status, http_status_code, records_received, error_message, raw_response
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING fetch_id
            """,
            (
                source[0],
                location_id,
                endpoint_name,
                requested_at,
                completed_at,
                status,
                http_status_code,
                records_received,
                error_message,
                Jsonb(raw_response) if raw_response is not None else None,
            ),
        ).fetchone()

    return result[0]

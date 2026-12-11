"""PostgreSQL connection dependency shared by API routes."""

from collections.abc import Iterator

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row

from app.config import get_database_url


def get_connection() -> Iterator[Connection]:
    """Yield one transaction-scoped PostgreSQL connection per request."""
    # The connection context commits on success and rolls back if route logic raises.
    with psycopg.connect(get_database_url(), row_factory=dict_row) as connection:
        yield connection
"""Environment-based application configuration."""

import os


def get_database_url() -> str:
    """Return the PostgreSQL URL or fail clearly when it is not configured."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    return database_url
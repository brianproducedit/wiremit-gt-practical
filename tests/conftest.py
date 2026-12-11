import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def test_database() -> str:
    if not TEST_DATABASE_URL:
        pytest.skip("Set TEST_DATABASE_URL to a disposable PostgreSQL test database")

    # This database is intentionally disposable: each run rebuilds its public schema.
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        connection.execute((ROOT / "schema.sql").read_text(encoding="utf-8"), prepare=False)
        connection.execute((ROOT / "seed.sql").read_text(encoding="utf-8"), prepare=False)
    return TEST_DATABASE_URL


@pytest.fixture
def seeded_database(test_database: str) -> str:
    with psycopg.connect(test_database) as connection:
        connection.execute("TRUNCATE transfers, recipients, customers RESTART IDENTITY CASCADE")
        connection.execute((ROOT / "seed.sql").read_text(encoding="utf-8"), prepare=False)
    return test_database


@pytest.fixture
def client(seeded_database: str, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("DATABASE_URL", seeded_database)
    return TestClient(app)
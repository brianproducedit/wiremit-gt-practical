import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import transfers


def test_health_returns_ok_when_database_is_available(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_503_when_database_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_connect(*args: object, **kwargs: object) -> None:
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(transfers.psycopg, "connect", fail_connect)

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable"}
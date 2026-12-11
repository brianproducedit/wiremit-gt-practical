from fastapi.testclient import TestClient

from app.database import get_connection
from app.main import app


def test_invalid_amount_is_http_400_without_database() -> None:
    app.dependency_overrides[get_connection] = lambda: None
    try:
        response = TestClient(app).post(
            "/transfers",
            json={"customerId": 1, "recipientId": 1, "amount": "9.99"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid request"


def test_float_amount_is_rejected_as_http_400() -> None:
    app.dependency_overrides[get_connection] = lambda: None
    try:
        response = TestClient(app).post(
            "/transfers",
            json={"customerId": 1, "recipientId": 1, "amount": 100.0},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
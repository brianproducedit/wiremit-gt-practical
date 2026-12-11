from fastapi.testclient import TestClient


def test_create_transfer_uses_decimal_fee_and_pending_status(client: TestClient) -> None:
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "100.00"},
    )

    assert response.status_code == 201
    assert response.json()["amount"] == "100.00"
    assert response.json()["fee"] == "3.00"
    assert response.json()["total"] == "103.00"
    assert response.json()["status"] == "PENDING"


def test_invalid_amount_returns_400(client: TestClient) -> None:
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "9.99"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid request"


def test_amount_boundaries_are_accepted(client: TestClient) -> None:
    minimum = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "10.00"},
    )
    maximum = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "1000.00"},
    )

    assert minimum.status_code == 201
    assert maximum.status_code == 201


def test_amount_above_maximum_returns_400(client: TestClient) -> None:
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "1000.01"},
    )

    assert response.status_code == 400


def test_missing_or_malformed_amount_returns_400(client: TestClient) -> None:
    missing = client.post("/transfers", json={"customerId": 1, "recipientId": 1})
    malformed = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "not-money"},
    )

    assert missing.status_code == 400
    assert malformed.status_code == 400


def test_unknown_customer_or_recipient_returns_400(client: TestClient) -> None:
    unknown_customer = client.post(
        "/transfers",
        json={"customerId": 999, "recipientId": 1, "amount": "100.00"},
    )
    unknown_recipient = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 999, "amount": "100.00"},
    )

    assert unknown_customer.status_code == 400
    assert unknown_recipient.status_code == 400


def test_recipient_belonging_to_another_customer_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 3, "amount": "100.00"},
    )

    assert response.status_code == 400


def test_get_existing_and_missing_transfer(client: TestClient) -> None:
    created = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "100.00"},
    )

    found = client.get(f"/transfers/{created.json()['id']}")
    missing = client.get("/transfers/99999")

    assert found.status_code == 200
    assert found.json()["id"] == created.json()["id"]
    assert missing.status_code == 404


def test_cancel_pending_transfer_and_conflict_on_repeat(client: TestClient) -> None:
    created = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "100.00"},
    )
    transfer_id = created.json()["id"]

    cancelled = client.patch(f"/transfers/{transfer_id}/cancel")
    repeated = client.patch(f"/transfers/{transfer_id}/cancel")
    missing = client.patch("/transfers/99999/cancel")

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert repeated.status_code == 409
    assert missing.status_code == 404


def test_cancel_existing_paid_transfer_returns_conflict(client: TestClient) -> None:
    response = client.patch("/transfers/4/cancel")

    assert response.status_code == 409


def test_customer_history_is_newest_first_and_filters_status(client: TestClient) -> None:
    all_transfers = client.get("/customers/1/transfers")
    pending = client.get("/customers/1/transfers?status=PENDING")

    timestamps = [item["createdAt"] for item in all_transfers.json()]
    assert timestamps == sorted(timestamps, reverse=True)
    assert all(item["status"] == "PENDING" for item in pending.json())
    assert client.get("/customers/1/transfers?status=UNKNOWN").status_code == 400
    assert client.get("/customers/999/transfers").status_code == 404
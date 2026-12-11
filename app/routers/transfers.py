"""Transfer request endpoints."""

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from psycopg import Connection

from app.config import get_database_url
from app.database import get_connection
from app.fees import calculate_fee, calculate_total
from app.schemas import TransferCreate, TransferOut, TransferStatus


router = APIRouter(tags=["transfers"])

TRANSFER_COLUMNS = """
    id, customer_id, recipient_id, amount, fee, total, status, created_at
"""


def serialize_transfer(row: dict) -> TransferOut:
    # String money fields preserve the exact two-decimal representation in JSON.
    return TransferOut(
        id=row["id"],
        customer_id=row["customer_id"],
        recipient_id=row["recipient_id"],
        amount=f"{row['amount']:.2f}",
        fee=f"{row['fee']:.2f}",
        total=f"{row['total']:.2f}",
        status=row["status"],
        created_at=row["created_at"],
    )


@router.post(
    "/transfers",
    response_model=TransferOut,
    status_code=status.HTTP_201_CREATED,
)
def create_transfer(
    request: TransferCreate,
    connection: Connection = Depends(get_connection),
) -> TransferOut:
    customer = connection.execute(
        "SELECT id FROM customers WHERE id = %s",
        (request.customer_id,),
    ).fetchone()
    if customer is None:
        raise HTTPException(status_code=400, detail="Customer does not exist")

    recipient = connection.execute(
        "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
        (request.recipient_id, request.customer_id),
    ).fetchone()
    if recipient is None:
        raise HTTPException(
            status_code=400,
            detail="Recipient does not exist for this customer",
        )

    fee = calculate_fee(request.amount)
    total = calculate_total(request.amount, fee)
    row = connection.execute(
        f"""
        INSERT INTO transfers
            (customer_id, recipient_id, amount, fee, total, status)
        VALUES (%s, %s, %s, %s, %s, 'PENDING')
        RETURNING {TRANSFER_COLUMNS}
        """,
        (request.customer_id, request.recipient_id, request.amount, fee, total),
    ).fetchone()
    return serialize_transfer(row)


@router.get("/transfers/{transfer_id}", response_model=TransferOut)
def get_transfer(
    transfer_id: int,
    connection: Connection = Depends(get_connection),
) -> TransferOut:
    row = connection.execute(
        f"SELECT {TRANSFER_COLUMNS} FROM transfers WHERE id = %s",
        (transfer_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return serialize_transfer(row)


@router.patch("/transfers/{transfer_id}/cancel", response_model=TransferOut)
def cancel_transfer(
    transfer_id: int,
    connection: Connection = Depends(get_connection),
) -> TransferOut:
    # The status predicate makes the state transition atomic under concurrent requests.
    row = connection.execute(
        f"""
        UPDATE transfers
        SET status = 'CANCELLED'
        WHERE id = %s AND status = 'PENDING'
        RETURNING {TRANSFER_COLUMNS}
        """,
        (transfer_id,),
    ).fetchone()
    if row is not None:
        return serialize_transfer(row)

    existing = connection.execute(
        "SELECT status FROM transfers WHERE id = %s",
        (transfer_id,),
    ).fetchone()
    if existing is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    raise HTTPException(
        status_code=409,
        detail=f"Transfer cannot be cancelled from {existing['status']} status",
    )


@router.get(
    "/customers/{customer_id}/transfers",
    response_model=list[TransferOut],
)
def list_customer_transfers(
    customer_id: int,
    transfer_status: TransferStatus | None = Query(default=None, alias="status"),
    connection: Connection = Depends(get_connection),
) -> list[TransferOut]:
    customer = connection.execute(
        "SELECT id FROM customers WHERE id = %s",
        (customer_id,),
    ).fetchone()
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    if transfer_status is None:
        rows = connection.execute(
            f"""
            SELECT {TRANSFER_COLUMNS} FROM transfers
            WHERE customer_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            (customer_id,),
        ).fetchall()
    else:
        rows = connection.execute(
            f"""
            SELECT {TRANSFER_COLUMNS} FROM transfers
            WHERE customer_id = %s AND status = %s
            ORDER BY created_at DESC, id DESC
            """,
            (customer_id, transfer_status.value),
        ).fetchall()
    return [serialize_transfer(row) for row in rows]


@router.get("/health")
def health() -> dict[str, str]:
    try:
        with psycopg.connect(get_database_url()) as connection:
            connection.execute("SELECT 1")
    except (psycopg.Error, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from error
    return {"status": "ok"}
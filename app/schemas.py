"""Validated request and response models for the transfer API."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.fees import MAXIMUM_AMOUNT, MINIMUM_AMOUNT


class TransferStatus(StrEnum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TransferCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    customer_id: int = Field(alias="customerId", gt=0)
    recipient_id: int = Field(alias="recipientId", gt=0)
    amount: Decimal

    @field_validator("amount", mode="before")
    @classmethod
    def amount_must_not_be_float(cls, value: Any) -> Any:
        # JSON decimals should arrive as strings so parsing never starts from a float.
        if isinstance(value, float):
            raise ValueError("amount must be a decimal string")
        return value

    @field_validator("amount")
    @classmethod
    def amount_must_be_finite_and_in_range(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("amount must be finite")
        if value < MINIMUM_AMOUNT or value > MAXIMUM_AMOUNT:
            raise ValueError("amount must be between 10.00 and 1000.00 USD")
        if value.as_tuple().exponent < -2:
            raise ValueError("amount must have no more than two decimal places")
        return value.quantize(Decimal("0.01"))


class TransferOut(BaseModel):
    id: int
    customer_id: int = Field(serialization_alias="customerId")
    recipient_id: int = Field(serialization_alias="recipientId")
    amount: str
    fee: str
    total: str
    status: TransferStatus
    created_at: datetime = Field(serialization_alias="createdAt")
from decimal import Decimal

import pytest

from app.fees import calculate_fee, calculate_total


@pytest.mark.parametrize(
    ("amount", "expected_fee"),
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)
def test_official_fee_examples(amount: str, expected_fee: str) -> None:
    fee = calculate_fee(Decimal(amount))

    assert fee == Decimal(expected_fee)
    assert fee.as_tuple().exponent == -2


def test_fee_rounds_half_up_to_cents() -> None:
    assert calculate_fee(Decimal("83.50")) == Decimal("2.51")


def test_total_is_amount_plus_fee_to_cents() -> None:
    amount = Decimal("100.00")
    fee = calculate_fee(amount)

    assert calculate_total(amount, fee) == Decimal("103.00")


@pytest.mark.parametrize("amount", [Decimal("NaN"), Decimal("Infinity")])
def test_non_finite_amount_is_rejected(amount: Decimal) -> None:
    with pytest.raises(ValueError, match="finite"):
        calculate_fee(amount)


def test_float_amount_is_rejected() -> None:
    with pytest.raises(TypeError, match="Decimal"):
        calculate_fee(100.0)  # type: ignore[arg-type]
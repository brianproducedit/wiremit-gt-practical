"""Exact USD fee and total calculations for transfer requests."""

from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")
FEE_RATE = Decimal("0.03")
MINIMUM_FEE = Decimal("2.00")
MINIMUM_AMOUNT = Decimal("10.00")
MAXIMUM_AMOUNT = Decimal("1000.00")


def calculate_fee(amount: Decimal) -> Decimal:
    """Return 3% of amount rounded to cents, with a USD 2.00 minimum."""
    if not isinstance(amount, Decimal):
        raise TypeError("amount must be a Decimal")
    if not amount.is_finite():
        raise ValueError("amount must be finite")

    # Round the percentage component before applying the contractual minimum.
    percentage_fee = (amount * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(percentage_fee, MINIMUM_FEE)


def calculate_total(amount: Decimal, fee: Decimal) -> Decimal:
    """Return the exact transfer amount plus fee."""
    return (amount + fee).quantize(CENT)
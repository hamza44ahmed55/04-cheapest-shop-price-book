"""Decimal money helpers. Floats are rejected everywhere."""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Iterable

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def as_decimal(value: object, what: str) -> Decimal:
    """Return ``value`` as a finite Decimal; accept Decimal or int, never float or bool."""
    if isinstance(value, (bool, float)):
        raise ValueError(f"{what} must be a Decimal, not {type(value).__name__}")
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    else:
        raise ValueError(f"{what} must be a Decimal, not {type(value).__name__}")
    if not number.is_finite():
        raise ValueError(f"{what} must be a finite number, got {value}")
    return number


AMOUNT_PATTERN = re.compile(r"^[+-]?\d+(\.\d+)?$")


def parse_amount(text: str, what: str) -> Decimal:
    """Parse a plain decimal string such as ``"12.50"`` into a finite Decimal.

    The pattern is the same one the browser engine uses, so a hand-edited file
    cannot parse in one engine and fail in the other: no exponents, no
    underscores, no thousands separators.
    """
    stripped = text.strip()
    if not AMOUNT_PATTERN.match(stripped):
        raise ValueError(f"{what}: {text!r} is not a decimal number")
    try:
        number = Decimal(stripped)
    except InvalidOperation:
        raise ValueError(f"{what}: {text!r} is not a decimal number") from None
    if not number.is_finite():
        raise ValueError(f"{what}: {text!r} is not a finite number")
    return number


def to_money(value: Decimal) -> Decimal:
    """Quantise an amount to 2dp using ROUND_HALF_UP."""
    return as_decimal(value, "amount").quantize(CENT, rounding=ROUND_HALF_UP)


def line_cost(unit_price: Decimal, quantity: Decimal) -> Decimal:
    """Cost of ``quantity`` units at ``unit_price``, rounded to the cent."""
    return to_money(as_decimal(unit_price, "unit price") * as_decimal(quantity, "quantity"))


def sum_money(amounts: Iterable[Decimal]) -> Decimal:
    """Sum amounts that are each rounded to the cent first."""
    total = ZERO
    for amount in amounts:
        total += to_money(amount)
    return to_money(total)

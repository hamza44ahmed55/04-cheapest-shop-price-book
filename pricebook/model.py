"""Plain data types and validation for the price book."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional

from pricebook.money import as_decimal

MIN_SHOPS = 1
MAX_SHOPS = 3


@dataclass(frozen=True)
class Price:
    """One shop's price for one item, in EGP per ``unit``."""

    item: str
    shop: str
    unit: str
    price: Decimal
    noted_on: Optional[str] = None
    note: Optional[str] = None


@dataclass(frozen=True)
class BasketLine:
    """A wanted quantity of an item, measured in ``unit``."""

    item: str
    quantity: Decimal
    unit: str


PriceBook = List[Price]
Basket = List[BasketLine]


def normalise_unit(unit: str) -> str:
    """Canonical form of a unit for matching: trimmed and case-folded."""
    return unit.strip().casefold()


def items(book: PriceBook) -> List[str]:
    """Distinct item names in the book, sorted."""
    return sorted({p.item for p in book})


def shops(book: PriceBook) -> List[str]:
    """Distinct shop names in the book, sorted."""
    return sorted({p.shop for p in book})


def _require_text(value: object, what: str) -> None:
    """Raise unless ``value`` is a non-blank string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{what} must be a non-empty string, got {value!r}")


def validate_price(price: Price, where: str = "price") -> None:
    """Raise ValueError if a Price has blank text fields or a bad amount."""
    _require_text(price.item, f"{where}.item")
    _require_text(price.shop, f"{where}.shop")
    _require_text(price.unit, f"{where}.unit")
    amount = as_decimal(price.price, f"{where}.price")
    if amount < 0:
        raise ValueError(f"{where}.price must not be negative, got {amount}")
    for field in ("noted_on", "note"):
        value = getattr(price, field)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{where}.{field} must be a string or None")


def validate_prices(book: PriceBook) -> None:
    """Validate every price in the book (an empty book is allowed)."""
    for index, price in enumerate(book):
        validate_price(price, f"prices[{index}]")


def validate_book(book: PriceBook) -> None:
    """Validate a book for analysis: it must be non-empty and well formed."""
    if not book:
        raise ValueError("The price book is empty; add at least one price first.")
    validate_prices(book)


def validate_basket(book: PriceBook, basket: Basket) -> None:
    """Raise ValueError for blank items, empty units, negative or non-Decimal
    quantities, and items that have no price anywhere in the book."""
    known = set(items(book))
    for index, line in enumerate(basket):
        where = f"Basket line {index + 1} ({line.item!r})"
        _require_text(line.item, f"Basket line {index + 1} item")
        if not isinstance(line.unit, str) or not line.unit.strip():
            raise ValueError(f"{where} has an empty unit.")
        quantity = as_decimal(line.quantity, f"{where} quantity")
        if quantity < 0:
            raise ValueError(f"{where} has a negative quantity ({quantity}).")
        if line.item not in known:
            raise ValueError(f"{where}: item {line.item!r} has no price anywhere in the book.")


def validate_max_shops(max_shops: int) -> None:
    """Raise ValueError unless ``max_shops`` is an int between 1 and 3."""
    if isinstance(max_shops, bool) or not isinstance(max_shops, int):
        raise ValueError(f"max_shops must be an integer, got {max_shops!r}")
    if not MIN_SHOPS <= max_shops <= MAX_SHOPS:
        raise ValueError(
            f"max_shops must be between {MIN_SHOPS} and {MAX_SHOPS}, got {max_shops}"
        )

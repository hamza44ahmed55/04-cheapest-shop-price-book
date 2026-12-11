"""JSON persistence with atomic writes and strict schema validation.

Shape: {"version": 1, "prices": [{"item", "shop", "unit", "price",
"noted_on", "note"}]} where "price" is always a decimal string.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from typing import Any, Dict, Optional

from pricebook.model import Price, PriceBook, validate_prices
from pricebook.money import parse_amount

VERSION = 1
PRICE_FIELDS = ("item", "shop", "unit", "price", "noted_on", "note")
TOP_FIELDS = ("version", "prices")


def price_to_json(price: Price) -> Dict[str, Optional[str]]:
    """Serialise one Price; the amount becomes a plain decimal string."""
    return {
        "item": price.item,
        "shop": price.shop,
        "unit": price.unit,
        "price": format(price.price, "f"),
        "noted_on": price.noted_on,
        "note": price.note,
    }


def book_to_json(book: PriceBook) -> Dict[str, Any]:
    """Serialise a whole book to the versioned JSON structure."""
    return {"version": VERSION, "prices": [price_to_json(p) for p in book]}


def save(book: PriceBook, path: str) -> None:
    """Write ``book`` to ``path`` atomically (temp file in same dir + os.replace)."""
    validate_prices(book)
    payload = json.dumps(book_to_json(book), indent=2, ensure_ascii=False) + "\n"
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(prefix=".pricebook-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
        # mkstemp creates the file 0600; a price book is not a secret, so give
        # it the mode a plainly created file would have had.
        os.chmod(path, 0o666 & ~_umask())
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp_path)
        raise


def _umask() -> int:
    """The process umask, read without leaving it changed."""
    current = os.umask(0)
    os.umask(current)
    return current


def _json_type(value: object) -> str:
    """Human name of a JSON value's type, for error messages."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    return "object"


def _required_text(entry: Dict[str, Any], field: str, where: str) -> str:
    """Fetch a required, non-blank string field."""
    if field not in entry:
        raise ValueError(f"{where}.{field}: missing required field")
    value = entry[field]
    if not isinstance(value, str):
        raise ValueError(f"{where}.{field}: expected a string, got {_json_type(value)}")
    if not value.strip():
        raise ValueError(f"{where}.{field}: must not be empty")
    return value


def _optional_text(entry: Dict[str, Any], field: str, where: str) -> Optional[str]:
    """Fetch an optional string field (absent or null means None)."""
    value = entry.get(field)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{where}.{field}: expected a string or null, got {_json_type(value)}")
    return value


def _parse_price_field(entry: Dict[str, Any], where: str) -> Any:
    """Fetch and parse the price, which must be a non-negative decimal string."""
    if "price" not in entry:
        raise ValueError(f"{where}.price: missing required field")
    raw = entry["price"]
    if not isinstance(raw, str):
        raise ValueError(
            f'{where}.price: expected a decimal string such as "12.50", got {_json_type(raw)}'
        )
    amount = parse_amount(raw, f"{where}.price")
    if amount < 0:
        raise ValueError(f"{where}.price: must not be negative, got {raw!r}")
    return amount


def price_from_json(entry: object, index: int) -> Price:
    """Validate and convert one JSON price entry."""
    where = f"prices[{index}]"
    if not isinstance(entry, dict):
        raise ValueError(f"{where}: expected an object, got {_json_type(entry)}")
    unknown = sorted(set(entry) - set(PRICE_FIELDS))
    if unknown:
        raise ValueError(f"{where}.{unknown[0]}: unknown field")
    return Price(
        item=_required_text(entry, "item", where),
        shop=_required_text(entry, "shop", where),
        unit=_required_text(entry, "unit", where),
        price=_parse_price_field(entry, where),
        noted_on=_optional_text(entry, "noted_on", where),
        note=_optional_text(entry, "note", where),
    )


def book_from_json(data: object) -> PriceBook:
    """Validate the top-level structure and convert it to a PriceBook."""
    if not isinstance(data, dict):
        raise ValueError(f"top level: expected an object, got {_json_type(data)}")
    unknown = sorted(set(data) - set(TOP_FIELDS))
    if unknown:
        raise ValueError(f"{unknown[0]}: unknown top-level field")
    if "version" not in data:
        raise ValueError("version: missing required field")
    version = data["version"]
    if type(version) is not int or version != VERSION:
        raise ValueError(f"version: unsupported value {version!r} (expected {VERSION})")
    if "prices" not in data:
        raise ValueError("prices: missing required field")
    prices = data["prices"]
    if not isinstance(prices, list):
        raise ValueError(f"prices: expected a list, got {_json_type(prices)}")
    return [price_from_json(entry, index) for index, entry in enumerate(prices)]


def load(path: str) -> PriceBook:
    """Read and validate a price book; raise ValueError naming the bad field."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: file is not valid UTF-8 ({exc})") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: not valid JSON ({exc.msg} at line {exc.lineno})") from None
    return book_from_json(data)

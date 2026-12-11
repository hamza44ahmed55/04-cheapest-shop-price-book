"""Write tests/expected-basket.json from the Python engine.

The browser engine is checked against these numbers, so the two cannot drift
apart silently.  Run from the project root:

    python3 tests/generate_expected.py
"""

from __future__ import annotations

import json
import pathlib
import sys
from decimal import Decimal

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pricebook.analysis import cheapest_by_item, compare_basket, split_basket  # noqa: E402
from pricebook.model import BasketLine, Price  # noqa: E402

CASES = [
    {
        "name": "sample_book",
        "book": [
            {"item": "أرز", "shop": "سوق الخضار", "unit": "kg", "price": "37.00"},
            {"item": "أرز", "shop": "كارفور", "unit": "kg", "price": "42.00"},
            {"item": "سكر", "shop": "كارفور", "unit": "kg", "price": "35.00"},
            {"item": "سكر", "shop": "بقالة الحاج سيد", "unit": "kg", "price": "34.00"},
            {"item": "زيت", "shop": "كارفور", "unit": "L", "price": "98.00"},
            {"item": "زيت", "shop": "بقالة الحاج سيد", "unit": "L", "price": "99.50"},
            {"item": "شاي", "shop": "كارفور", "unit": "pack", "price": "62.00"},
            {"item": "شاي", "shop": "بقالة الحاج سيد", "unit": "pack", "price": "64.00"},
        ],
        "basket": [
            {"item": "أرز", "quantity": "2", "unit": "kg"},
            {"item": "سكر", "quantity": "1", "unit": "kg"},
            {"item": "زيت", "quantity": "1", "unit": "L"},
            {"item": "شاي", "quantity": "1", "unit": "pack"},
        ],
        "max_shops": 2,
    },
    {
        "name": "tie_on_price",
        "book": [
            {"item": "لبن", "shop": "بقالة أ", "unit": "L", "price": "31.00"},
            {"item": "لبن", "shop": "بقالة ب", "unit": "L", "price": "31.00"},
            {"item": "لبن", "shop": "بقالة ج", "unit": "L", "price": "33.25"},
        ],
        "basket": [{"item": "لبن", "quantity": "3", "unit": "L"}],
        "max_shops": 2,
    },
    {
        "name": "incompatible_unit",
        "book": [
            {"item": "عدس", "shop": "سوق الخضار", "unit": "kg", "price": "52.00"},
            {"item": "عدس", "shop": "كارفور", "unit": "500g", "price": "28.00"},
            {"item": "أرز", "shop": "كارفور", "unit": "kg", "price": "42.00"},
        ],
        "basket": [
            {"item": "عدس", "quantity": "1", "unit": "kg"},
            {"item": "أرز", "quantity": "1", "unit": "kg"},
        ],
        "max_shops": 3,
    },
    {
        "name": "three_shops_win",
        "book": [
            {"item": "أرز", "shop": "أ", "unit": "kg", "price": "37.00"},
            {"item": "أرز", "shop": "ب", "unit": "kg", "price": "40.00"},
            {"item": "أرز", "shop": "ج", "unit": "kg", "price": "41.00"},
            {"item": "سكر", "shop": "أ", "unit": "kg", "price": "36.00"},
            {"item": "سكر", "shop": "ب", "unit": "kg", "price": "34.00"},
            {"item": "سكر", "shop": "ج", "unit": "kg", "price": "35.50"},
            {"item": "شاي", "shop": "أ", "unit": "pack", "price": "63.00"},
            {"item": "شاي", "shop": "ب", "unit": "pack", "price": "62.50"},
            {"item": "شاي", "shop": "ج", "unit": "pack", "price": "61.00"},
        ],
        "basket": [
            {"item": "أرز", "quantity": "1", "unit": "kg"},
            {"item": "سكر", "quantity": "1", "unit": "kg"},
            {"item": "شاي", "quantity": "1", "unit": "pack"},
        ],
        "max_shops": 3,
    },
    {
        "name": "mixed_units_same_item",
        "book": [
            {"item": "عدس", "shop": "سوق الخضار", "unit": "kg", "price": "52.00"},
            {"item": "عدس", "shop": "كارفور", "unit": "500g", "price": "28.00"},
            {"item": "أرز", "shop": "كارفور", "unit": "KG", "price": "42.00"},
            {"item": "أرز", "shop": "سوق الخضار", "unit": "kg", "price": "37.00"},
        ],
        "basket": [
            {"item": "عدس", "quantity": "1", "unit": "kg"},
            {"item": "أرز", "quantity": "1", "unit": "kg"},
        ],
        "max_shops": 2,
    },
    {
        "name": "empty_basket",
        "book": [
            {"item": "أرز", "shop": "كارفور", "unit": "kg", "price": "42.00"},
            {"item": "أرز", "shop": "سوق الخضار", "unit": "kg", "price": "37.00"},
        ],
        "basket": [],
        "max_shops": 2,
    },
    {
        "name": "awkward_quantities",
        "book": [
            {"item": "لحم", "shop": "جزار", "unit": "kg", "price": "399.99"},
            {"item": "لحم", "shop": "سوق", "unit": "kg", "price": "410.05"},
        ],
        "basket": [{"item": "لحم", "quantity": "1.5", "unit": "kg"}],
        "max_shops": 2,
    },
]


def as_book(rows):
    return [Price(item=r["item"], shop=r["shop"], unit=r["unit"],
                  price=Decimal(r["price"])) for r in rows]


def as_basket(rows):
    return [BasketLine(item=r["item"], quantity=Decimal(r["quantity"]), unit=r["unit"])
            for r in rows]


def build_case(case):
    book = as_book(case["book"])
    basket = as_basket(case["basket"])
    cheapest = cheapest_by_item(book)
    comparison = compare_basket(book, basket)
    split = split_basket(book, basket, max_shops=case["max_shops"])
    return {
        "name": case["name"],
        "book": case["book"],
        "basket": case["basket"],
        "max_shops": case["max_shops"],
        "expect": {
            "cheapest_by_item": [
                {
                    "item": row["item"],
                    "unit": row["unit"],
                    "shop": row["shop"],
                    "unit_price": format(row["unit_price"], "f"),
                    "tied_with": row["tied_with"],
                }
                for row in cheapest
            ],
            "shops": [
                {
                    "shop": row["shop"],
                    "complete": row["complete"],
                    "total": format(row["total"], "f"),
                    "missing": row["missing"],
                    "incompatible": row["incompatible"],
                }
                for row in comparison["shops"]
            ],
            "cheapest": comparison["cheapest"],
            "cheapest_total": None if comparison["cheapest_total"] is None
            else format(comparison["cheapest_total"], "f"),
            "split": {
                "error": split.get("error"),
                "shops": split.get("shops", []),
                "total": None if "error" in split else format(split["total"], "f"),
                "saving": None if "error" in split or split.get("saving_vs_best_single") is None
                else format(split["saving_vs_best_single"], "f"),
                "assignments": [] if "error" in split else [
                    {
                        "item": row["item"],
                        "quantity": format(row["quantity"], "f"),
                        "unit": row["unit"],
                        "shop": row["shop"],
                        "line_total": format(row["line_total"], "f"),
                    }
                    for row in split["assignments"]
                ],
            },
        },
    }


def main():
    payload = [build_case(case) for case in CASES]
    out = ROOT / "tests" / "expected-basket.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out} with {len(payload)} cases")


if __name__ == "__main__":
    main()

"""Price-book analysis and basket comparison utilities."""

from decimal import Decimal
from itertools import combinations
from typing import Any

from pricebook.model import (
    Basket,
    PriceBook,
    normalise_unit,
    shops,
    validate_basket,
    validate_book,
    validate_max_shops,
)
from pricebook.money import ZERO, line_cost, sum_money


def cheapest_by_item(book: PriceBook) -> list[dict[str, Any]]:
    """Each item and unit with its cheapest price, and any shops tied there.

    Grouped by item *and* unit: a price of 28.00 per 500g is not a cheaper
    price than 52.00 per kg, it is a different question.
    """
    validate_book(book)

    grouped: dict[tuple[str, str], list[Any]] = {}
    for price in book:
        grouped.setdefault((price.item, normalise_unit(price.unit)), []).append(price)

    rows: list[dict[str, Any]] = []
    for key in sorted(grouped):
        prices = grouped[key]
        lowest_price = min(price.price for price in prices)
        tied_prices = [price for price in prices if price.price == lowest_price]
        winner = min(tied_prices, key=lambda price: price.shop)
        tied_shops = sorted({price.shop for price in tied_prices if price.shop != winner.shop})
        rows.append(
            {
                "item": winner.item,
                "unit": winner.unit,
                "shop": winner.shop,
                "unit_price": winner.price,
                "tied_with": tied_shops,
            }
        )
    return rows


def compare_basket(
    book: PriceBook, basket: Basket
) -> dict[str, Any]:
    """Compare the basket's available prices at every shop in the book."""
    validate_book(book)
    validate_basket(book, basket)
    basket = [line for line in basket if line.quantity != 0]

    shop_names = shops(book)
    shop_results: list[dict[str, Any]] = []

    for shop in shop_names:
        supplied_costs: list[Decimal] = []
        missing: list[str] = []
        incompatible: list[str] = []

        for line in basket:
            item_prices = [
                price
                for price in book
                if price.shop == shop and price.item == line.item
            ]
            matching_prices = [
                price for price in item_prices
                if normalise_unit(price.unit) == normalise_unit(line.unit)
            ]

            if matching_prices:
                best_price = min(price.price for price in matching_prices)
                supplied_costs.append(line_cost(best_price, line.quantity))
            elif item_prices:
                incompatible.append(line.item)
            else:
                missing.append(line.item)

        total = sum_money(supplied_costs)
        shop_results.append(
            {
                "shop": shop,
                "complete": not missing and not incompatible,
                "total": total,
                "missing": missing,
                "incompatible": incompatible,
            }
        )

    complete = sorted(
        (result for result in shop_results if result["complete"]),
        key=lambda result: (result["total"], result["shop"]),
    )
    # An empty basket makes every shop "complete" at 0.00; naming one of them
    # cheapest would be an answer to a question nobody asked.
    cheapest = complete[0] if complete and basket else None

    return {
        "shops": shop_results,
        "complete": complete,
        "cheapest": cheapest["shop"] if cheapest else None,
        "cheapest_total": cheapest["total"] if cheapest else None,
    }


def split_basket(
    book: PriceBook, basket: Basket, max_shops: int = 2
) -> dict[str, Any]:
    """Find the cheapest feasible assignment of basket lines to shops."""
    validate_book(book)
    validate_basket(book, basket)
    validate_max_shops(max_shops)
    basket = [line for line in basket if line.quantity != 0]

    if not basket:
        return {
            "assignments": [],
            "shops": [],
            "total": ZERO,
            "saving_vs_best_single": None,
        }

    shop_names = shops(book)
    line_options: list[list[Any]] = []
    unsupported: list[str] = []

    for line in basket:
        options = [
            price
            for price in book
            if price.item == line.item
            and normalise_unit(price.unit) == normalise_unit(line.unit)
        ]
        if not options and line.item not in unsupported:
            unsupported.append(line.item)
        line_options.append(options)

    if unsupported:
        return {"error": "No shop can supply: " + ", ".join(unsupported)}

    best_key: tuple[Any, ...] | None = None
    best_assignments: list[dict[str, Any]] | None = None
    best_shops: list[str] | None = None
    best_total: Decimal | None = None

    for size in range(1, min(max_shops, len(shop_names)) + 1):
        for shop_group in combinations(shop_names, size):
            assignments: list[dict[str, Any]] = []
            line_shop_names: list[str] = []
            costs: list[Decimal] = []
            feasible = True

            for line, options in zip(basket, line_options):
                candidates = [
                    price for price in options if price.shop in shop_group
                ]
                if not candidates:
                    feasible = False
                    break

                winner = min(
                    candidates, key=lambda price: (price.price, price.shop)
                )
                cost = line_cost(winner.price, line.quantity)
                assignments.append(
                    {
                        "item": line.item,
                        "quantity": line.quantity,
                        "unit": line.unit,
                        "shop": winner.shop,
                        "line_total": cost,
                    }
                )
                line_shop_names.append(winner.shop)
                costs.append(cost)

            if not feasible:
                continue

            total = sum_money(costs)
            used_shops = sorted(set(line_shop_names))
            # Fewer shops first at an equal total: a tie should not send
            # someone to a second shop for nothing.
            key = (total, len(used_shops), tuple(used_shops), tuple(line_shop_names))

            if best_key is None or key < best_key:
                best_key = key
                best_assignments = assignments
                best_shops = used_shops
                best_total = total

    if best_assignments is None or best_shops is None or best_total is None:
        item_names = list(dict.fromkeys(line.item for line in basket))
        return {
            "error": "No shop combination can supply: " + ", ".join(item_names)
        }

    comparison = compare_basket(book, basket)
    best_single_total = comparison["cheapest_total"]
    saving = (
        max(ZERO, best_single_total - best_total)
        if best_single_total is not None
        else None
    )

    return {
        "assignments": best_assignments,
        "shops": best_shops,
        "total": best_total,
        "saving_vs_best_single": saving,
    }

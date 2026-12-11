import unittest
from decimal import Decimal

from pricebook.analysis import cheapest_by_item, compare_basket, split_basket
from pricebook.model import BasketLine, Price


class AnalysisTests(unittest.TestCase):
    def test_cheapest_by_item_reports_tied_shops(self) -> None:
        book = [
            Price("Apples", "Market", "each", Decimal("1.25")),
            Price("Apples", "Corner", "each", Decimal("1.25")),
            Price("Apples", "Value", "each", Decimal("1.50")),
        ]

        result = cheapest_by_item(book)

        self.assertEqual(
            result,
            [
                {
                    "item": "Apples",
                    "unit": "each",
                    "shop": "Corner",
                    "unit_price": Decimal("1.25"),
                    "tied_with": ["Market"],
                }
            ],
        )

    def test_mixed_units_are_not_compared_with_each_other(self) -> None:
        # 28.00 per 500g is not cheaper than 52.00 per kg: different question.
        book = [
            Price("عدس", "سوق الخضار", "kg", Decimal("52.00")),
            Price("عدس", "كارفور", "500g", Decimal("28.00")),
        ]

        rows = cheapest_by_item(book)

        self.assertEqual([row["unit"] for row in rows], ["500g", "kg"])
        self.assertEqual([row["shop"] for row in rows], ["كارفور", "سوق الخضار"])

    def test_a_line_asking_for_nothing_blocks_no_shop(self) -> None:
        book = [
            Price("Rice", "Market", "kg", Decimal("3.00")),
            Price("Tea", "Corner", "pack", Decimal("5.00")),
        ]
        basket = [BasketLine("Rice", Decimal("0"), "kg")]

        result = compare_basket(book, basket)

        self.assertTrue(all(shop["complete"] for shop in result["shops"]))
        self.assertEqual([shop["missing"] for shop in result["shops"]], [[], []])

    def test_an_empty_basket_has_no_cheapest_shop(self) -> None:
        book = [Price("Rice", "Market", "kg", Decimal("3.00"))]

        result = compare_basket(book, [])

        self.assertIsNone(result["cheapest"])
        self.assertIsNone(result["cheapest_total"])
        split = split_basket(book, [], max_shops=2)
        self.assertEqual(split["total"], Decimal("0.00"))
        self.assertEqual(split["shops"], [])

    def test_a_tie_does_not_send_you_to_a_second_shop(self) -> None:
        book = [
            Price("A", "S1", "kg", Decimal("10.00")),
            Price("B", "S1", "kg", Decimal("10.00")),
            Price("A", "S2", "kg", Decimal("10.00")),
            Price("B", "S2", "kg", Decimal("10.00")),
        ]
        basket = [BasketLine("A", Decimal("1"), "kg"), BasketLine("B", Decimal("1"), "kg")]

        result = split_basket(book, basket, max_shops=2)

        self.assertEqual(result["total"], Decimal("20.00"))
        self.assertEqual(len(result["shops"]), 1)

    def test_a_unit_written_in_another_case_still_matches(self) -> None:
        book = [
            Price("Rice", "Market", "kg", Decimal("3.00")),
            Price("Rice", "Corner", "KG", Decimal("4.00")),
        ]
        basket = [BasketLine("Rice", Decimal("1"), "kg")]

        result = compare_basket(book, basket)

        self.assertTrue(all(shop["complete"] for shop in result["shops"]))
        self.assertEqual(result["cheapest"], "Market")

    def test_different_unit_is_incompatible(self) -> None:
        book = [
            Price("Rice", "Market", "kg", Decimal("3.00")),
            Price("Rice", "Corner", "each", Decimal("2.00")),
        ]
        basket = [BasketLine("Rice", Decimal("1"), "kg")]

        result = compare_basket(book, basket)
        corner = next(shop for shop in result["shops"] if shop["shop"] == "Corner")

        self.assertFalse(corner["complete"])
        self.assertEqual(corner["incompatible"], ["Rice"])
        self.assertEqual(corner["missing"], [])

    def test_shop_missing_an_item_is_incomplete(self) -> None:
        book = [
            Price("Bread", "Market", "each", Decimal("2.00")),
            Price("Milk", "Market", "each", Decimal("1.50")),
            Price("Bread", "Corner", "each", Decimal("2.25")),
        ]
        basket = [
            BasketLine("Bread", Decimal("1"), "each"),
            BasketLine("Milk", Decimal("1"), "each"),
        ]

        result = compare_basket(book, basket)
        corner = next(shop for shop in result["shops"] if shop["shop"] == "Corner")

        self.assertFalse(corner["complete"])
        self.assertEqual(corner["missing"], ["Milk"])
        self.assertEqual(corner["incompatible"], [])

    def test_split_beats_best_single_shop_with_exact_total(self) -> None:
        book = [
            Price("Bread", "A", "each", Decimal("2.00")),
            Price("Milk", "A", "each", Decimal("3.00")),
            Price("Bread", "B", "each", Decimal("1.50")),
            Price("Milk", "B", "each", Decimal("4.00")),
        ]
        basket = [
            BasketLine("Bread", Decimal("1"), "each"),
            BasketLine("Milk", Decimal("1"), "each"),
        ]

        result = split_basket(book, basket, max_shops=2)

        self.assertEqual(result["total"], Decimal("4.50"))
        self.assertEqual(result["shops"], ["A", "B"])
        self.assertEqual(result["saving_vs_best_single"], Decimal("0.50"))
        self.assertEqual(
            [(line["item"], line["shop"], line["line_total"])
             for line in result["assignments"]],
            [
                ("Bread", "B", Decimal("1.50")),
                ("Milk", "A", Decimal("3.00")),
            ],
        )

    def test_split_errors_when_item_is_unsupplied_in_basket_unit(self) -> None:
        book = [Price("Rice", "Market", "each", Decimal("2.00"))]
        basket = [BasketLine("Rice", Decimal("1"), "kg")]

        result = split_basket(book, basket)

        self.assertIn("Rice", result["error"])

    def test_max_shops_one_matches_cheapest_complete_shop(self) -> None:
        book = [
            Price("Bread", "A", "each", Decimal("2.00")),
            Price("Milk", "A", "each", Decimal("1.00")),
            Price("Bread", "B", "each", Decimal("1.00")),
            Price("Milk", "B", "each", Decimal("3.00")),
        ]
        basket = [
            BasketLine("Bread", Decimal("1"), "each"),
            BasketLine("Milk", Decimal("1"), "each"),
        ]

        comparison = compare_basket(book, basket)
        result = split_basket(book, basket, max_shops=1)

        self.assertEqual(result["total"], comparison["cheapest_total"])

    def test_line_cost_rounds_quantity_times_price_to_cents(self) -> None:
        book = [Price("Apples", "Market", "kg", Decimal("12.99"))]
        basket = [BasketLine("Apples", Decimal("0.333"), "kg")]

        result = split_basket(book, basket, max_shops=1)

        self.assertEqual(result["assignments"][0]["line_total"], Decimal("4.33"))
        self.assertEqual(result["total"], Decimal("4.33"))


if __name__ == "__main__":
    unittest.main()

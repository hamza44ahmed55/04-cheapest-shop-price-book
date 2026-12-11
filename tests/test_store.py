import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from pricebook.model import Price
from pricebook.store import load, save


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.book = [
            Price(
                "Apples",
                "Market",
                "kg",
                Decimal("2.35"),
                noted_on="2024-01-02",
                note="Sale",
            ),
            Price("Milk", "Corner", "each", Decimal("1.50")),
        ]
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "prices.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_save_then_load_round_trips_exactly(self) -> None:
        save(self.book, self.path)

        self.assertEqual(load(self.path), self.book)
        self.assertEqual(
            [price.price for price in load(self.path)],
            [Decimal("2.35"), Decimal("1.50")],
        )

    def test_saved_price_is_a_json_string(self) -> None:
        save(self.book, self.path)
        data = json.loads(self.path.read_text(encoding="utf-8"))

        self.assertIsInstance(data["prices"][0]["price"], str)

    def test_saving_twice_leaves_a_valid_file(self) -> None:
        save(self.book, self.path)
        save(self.book, self.path)

        self.assertEqual(load(self.path), self.book)

    def test_corrupted_file_raises_value_error(self) -> None:
        self.path.write_text("{this is not valid JSON", encoding="utf-8")

        with self.assertRaises(ValueError):
            load(self.path)

    def test_missing_version_key_raises_value_error(self) -> None:
        save(self.book, self.path)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        del data["version"]
        self.path.write_text(json.dumps(data), encoding="utf-8")

        with self.assertRaises(ValueError):
            load(self.path)

    def test_float_price_in_json_raises_value_error(self) -> None:
        save(self.book, self.path)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["prices"][0]["price"] = 2.35
        self.path.write_text(json.dumps(data), encoding="utf-8")

        with self.assertRaises(ValueError):
            load(self.path)


if __name__ == "__main__":
    unittest.main()

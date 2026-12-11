import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

def _umask():
    current = os.umask(0)
    os.umask(current)
    return current


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = os.path.join(ROOT, "price_book.py")
PRICES = os.path.join(ROOT, "data", "example-prices.json")
BASKET = os.path.join(ROOT, "data", "example-basket.json")


def run(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, ENTRY, *args], capture_output=True,
                       text=True, encoding="utf-8", cwd=ROOT, env=env)
    return p.returncode, p.stdout, p.stderr


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.book = os.path.join(self.tmp, "book.json")
        shutil.copy(PRICES, self.book)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def assertFails(self, code, err):
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_cheapest_english(self):
        code, out, err = run("cheapest", self.book)
        self.assertEqual(code, 0, err)
        self.assertIn("EGP 37.00", out)
        self.assertIn("بقالة الحاج سيد", out)
        self.assertIn("Shop", out)

    def test_cheapest_arabic(self):
        code, out, err = run("cheapest", self.book, "--lang", "ar")
        self.assertEqual(code, 0, err)
        self.assertIn("37.00 ج.م", out)
        self.assertIn("المحل", out)
        for line in out.splitlines():
            self.assertLessEqual(len(line), 80)

    def test_basket(self):
        code, out, err = run("basket", self.book, "--basket", BASKET)
        self.assertEqual(code, 0, err)
        incomplete = [l for l in out.splitlines() if l.startswith("سوق الخضار")]
        self.assertTrue(incomplete)
        self.assertIn("شاي", incomplete[0])
        self.assertIn("Cheapest complete shop: بقالة الحاج سيد", out)
        self.assertIn("more", out)

    def test_split(self):
        code, out, err = run("split", self.book, "--basket", BASKET, "--shops", "2")
        self.assertEqual(code, 0, err)
        self.assertIn("Saving vs cheapest single shop: EGP", out)
        self.assertIn("Total", out)

    def test_add_then_list(self):
        code, out, err = run("add", self.book, "--item", "فول", "--shop", "كارفور",
                             "--unit", "kg", "--price", "45.25", "--noted-on", "2024-05-01")
        self.assertEqual(code, 0, err)
        self.assertIn("EGP 45.25", out)
        code, out, err = run("list", self.book)
        self.assertEqual(code, 0, err)
        self.assertIn("فول", out)
        self.assertIn("EGP 45.25", out)

    def test_adding_a_second_price_for_the_same_shelf_replaces_it(self):
        first = run("add", self.book, "--item", "فول", "--shop", "كارفور",
                    "--unit", "kg", "--price", "45.25")
        self.assertEqual(first[0], 0, first[2])
        self.assertIn("Added price", first[1])
        second = run("add", self.book, "--item", "فول", "--shop", "كارفور",
                     "--unit", "kg", "--price", "44.00")
        self.assertEqual(second[0], 0, second[2])
        self.assertIn("Updated price", second[1])
        code, out, err = run("list", self.book, "--json")
        self.assertEqual(code, 0, err)
        rows = [row for row in json.loads(out) if row["item"] == "فول"]
        self.assertEqual(len(rows), 1, "the shelf keeps one current price")
        self.assertEqual(rows[0]["price"], "44.00")

    def test_json_shape(self):
        code, out, err = run("cheapest", self.book, "--json")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        rice = [row for row in data if row["item"] == "أرز"]
        self.assertEqual(len(rice), 1)
        self.assertEqual(rice[0]["unit_price"], "37.00")
        self.assertEqual(rice[0]["unit"], "kg")
        self.assertIsInstance(rice[0]["unit_price"], str)
        code, out, err = run("basket", self.book, "--basket", BASKET, "--json")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertIn("shops", data)
        self.assertIsInstance(data["cheapest_total"], str)

    def test_help_flag(self):
        code, out, err = run("--help")
        self.assertEqual(code, 0, err)
        self.assertIn("commands:", out)
        self.assertIn("split", out)

    def test_float_quantity_is_refused_by_name(self):
        basket = os.path.join(self.tmp, "float-basket.json")
        with open(basket, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "lines": [{"item": "أرز", "quantity": 1.5, "unit": "kg"}]},
                      handle, ensure_ascii=False)
        code, _, err = run("basket", self.book, "--basket", basket)
        self.assertFails(code, err)
        self.assertIn("float", err)

    def test_json_keeps_every_digit_of_a_quantity(self):
        basket = os.path.join(self.tmp, "thirds-basket.json")
        with open(basket, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "lines": [{"item": "أرز", "quantity": "0.333", "unit": "kg"}]},
                      handle, ensure_ascii=False)
        code, out, err = run("split", self.book, "--basket", basket, "--json")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual(data["assignments"][0]["quantity"], "0.333")

    def test_empty_basket_says_so(self):
        basket = os.path.join(self.tmp, "empty-basket.json")
        with open(basket, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "lines": []}, handle)
        code, out, err = run("basket", self.book, "--basket", basket)
        self.assertEqual(code, 0, err)
        self.assertIn("basket is empty", out)
        self.assertNotIn("Cheapest complete shop", out)

    def test_saved_book_is_readable_by_other_users(self):
        code, _, err = run("add", self.book, "--item", "فول", "--shop", "كارفور",
                           "--unit", "kg", "--price", "45.25")
        self.assertEqual(code, 0, err)
        mode = os.stat(self.book).st_mode & 0o777
        self.assertEqual(mode, 0o666 & ~_umask(), "the saved book keeps a normal file mode")

    def test_unknown_command(self):
        code, _, err = run("frobnicate", self.book)
        self.assertFails(code, err)
        self.assertIn("frobnicate", err)

    def test_no_command(self):
        code, _, err = run()
        self.assertFails(code, err)

    def test_missing_file(self):
        code, _, err = run("list", os.path.join(self.tmp, "nope.json"))
        self.assertFails(code, err)
        self.assertIn("nope.json", err)

    def test_invalid_json(self):
        with open(self.book, "w") as f:
            f.write("{not json")
        code, _, err = run("list", self.book)
        self.assertFails(code, err)

    def test_bad_price(self):
        code, _, err = run("add", self.book, "--item", "x", "--shop", "y",
                           "--unit", "kg", "--price", "abc")
        self.assertFails(code, err)
        self.assertIn("price", err)

    def test_bad_lang(self):
        code, _, err = run("cheapest", self.book, "--lang", "fr")
        self.assertFails(code, err)

    def test_unknown_option(self):
        code, _, err = run("cheapest", self.book, "--colour")
        self.assertFails(code, err)
        self.assertIn("--colour", err)

    def test_bad_shops(self):
        code, _, err = run("split", self.book, "--basket", BASKET, "--shops", "4")
        self.assertFails(code, err)


if __name__ == "__main__":
    unittest.main()

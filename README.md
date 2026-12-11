# دفتر أسعار السوق / Cheapest shop price book

Project 4 of 100. The idea: **lists and dictionaries**.

Rice is 37 EGP a kilo at the vegetable market, 39.50 at the corner grocer and 42 at the
supermarket. Sugar is cheapest at the grocer. Nobody remembers any of this, so the shopping gets
done in one shop, the one that happens to be closest or the one that "feels cheap", and the
difference is a few pounds a week that nobody can name.

Keeping the prices is the easy half. The half that is worth a program is the question after it:
given this list of things I need, which shop do I go to, and is it worth walking to a second one?
The shop with the cheapest rice is not the answer, because it has to have the tea as well.

**One idea: the cheapest shop for a basket is not the shop that is cheapest for each item, so
price the whole basket at every shop, then try every split between up to three shops and keep the
one that comes out lowest.** It would be used for real by whoever does the week's shopping and is
willing to walk to two shops to save eighteen pounds, and by a small grocer who wants to know what
a competitor's basket costs.

The prices in `data/example-prices.json` are made up: one basket, three shops in Aswan, priced on
one day. They are an example of the shape of the data, not a price list. Replace them with your
own and the tool answers for your street.

## The rules it applies

| Question | Rule used here |
| --- | --- |
| Comparing prices | as whole piastres, rounded half-up at the line, never floating point |
| Cheapest per item | listed once per item and unit, so a price per `500g` is never compared with a price per `kg` |
| Matching a basket line to a price | same item and same unit; a price per `500g` is never used for a line in `kg` |
| A shop that lacks an item | the shop's total is marked `missing:` and it cannot be the cheapest complete shop |
| A shop that quotes the item in another unit | marked `different unit:` rather than priced |
| Choosing a split | every combination of one, two or three shops is priced; the lowest total wins |
| A tie | broken by shop name, so the same data always gives the same answer |
| Saving | measured against the cheapest complete single shop, never shown as negative, and reported as nothing to compare when no single shop has everything |
| Adding a price | a new price for the same item, shop and unit replaces the old one, so a shelf has one current price |

## Command line

```bash
python3 price_book.py list data/example-prices.json
python3 price_book.py cheapest data/example-prices.json
python3 price_book.py basket data/example-prices.json --basket data/example-basket.json
python3 price_book.py split data/example-prices.json --basket data/example-basket.json
python3 price_book.py split data/example-prices.json --basket data/example-basket.json --shops 3
python3 price_book.py add data/example-prices.json --item أرز --shop كارفور --unit kg --price 42.00
```

Every command takes `--json`, and `--lang ar` for Arabic column headings. The bundled basket is
two kilos of rice, a kilo of sugar, a litre of oil, half a kilo of lentils, tea and milk. On the
bundled prices:

- the grocer is the cheapest shop that has everything, at 343.50 EGP, with the supermarket 1.50
  behind it;
- the vegetable market is cheapest for three of the six items but has no tea, so it cannot be
  compared at all as a single shop;
- splitting between two shops comes to 326.00 EGP, 17.50 less than the best single shop, and
  three shops only finds another 1.00 on top of that.

A price file that is not the documented shape is refused with the field named, and the file is
written atomically so a crash mid-save cannot leave half a price book behind.

## The page

`docs/index.html` is the same comparison in one page: change a quantity, add an item with its
unit, and the shop totals and the split update. It opens in Arabic, right to left, on the bundled
example, with an English toggle (and `?lang=en` in the URL). No build step and no network calls;
the page carries its own copy of the example prices in `docs/sample-data.js`, and a test fails if
that copy ever drifts from `data/example-prices.json`.

The page prices that bundled example only: it has no way to load your own file, so for your own
prices use the command line.

Live: <https://hamza44ahmed55.github.io/04-cheapest-shop-price-book/>

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'   # 38 tests: engine, store and command line
node tests/test_pricebook_js.js                        # browser engine, 153 checks
python3 tests/generate_expected.py                     # rewrites tests/expected-basket.json
```

The second suite replays `tests/expected-basket.json`, which the Python engine generates for seven
books and baskets (a tie, a unit that does not match, a three-shop split, a half-kilo quantity, an
item no shop stocks, one item priced per `kg` and per `500g`, and an empty basket), so the page and
the command line cannot drift apart without a test failing.

## Licence

MIT.

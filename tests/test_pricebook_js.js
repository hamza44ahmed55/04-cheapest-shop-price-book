/* The browser engine must produce the same numbers as the Python one.
   Run with:  node tests/test_pricebook_js.js
   Expected values come from tests/generate_expected.py. */
'use strict';

const assert = require('assert');
const path = require('path');

const engine = require(path.join(__dirname, '..', 'docs', 'pricebook.js'));
const cases = require(path.join(__dirname, 'expected-basket.json'));
const sample = require(path.join(__dirname, '..', 'docs', 'sample-data.js'));

let checks = 0;
function is(actual, expected, message) {
  assert.deepStrictEqual(actual, expected, message);
  checks += 1;
}

for (const testCase of cases) {
  const label = testCase.name + ': ';
  const book = testCase.book;
  const basket = testCase.basket;
  const expect = testCase.expect;

  const cheapest = engine.cheapestByItem(book);
  is(cheapest.map((row) => [row.item, row.unit, row.shop, row.unit_price, row.tied_with]),
     expect.cheapest_by_item.map((row) => [row.item, row.unit, row.shop, row.unit_price, row.tied_with]),
     label + 'cheapest rows');

  const comparison = engine.compareBasket(book, basket);
  is(comparison.shops.length, expect.shops.length, label + 'shop count');
  comparison.shops.forEach((row, index) => {
    const wanted = expect.shops[index];
    is(row.shop, wanted.shop, label + 'shop ' + index + ' name');
    is(row.complete, wanted.complete, label + wanted.shop + ' complete');
    is(engine.centsToText(row.total), wanted.total, label + wanted.shop + ' total');
    is(row.missing, wanted.missing, label + wanted.shop + ' missing');
    is(row.incompatible, wanted.incompatible, label + wanted.shop + ' incompatible');
  });
  is(comparison.cheapest, expect.cheapest, label + 'cheapest shop');
  is(comparison.cheapest_total === null ? null : engine.centsToText(comparison.cheapest_total),
     expect.cheapest_total, label + 'cheapest total');

  const split = engine.splitBasket(book, basket, testCase.max_shops);
  if (expect.split.error) {
    is(split.error, expect.split.error, label + 'split error');
  } else {
    is(split.shops, expect.split.shops, label + 'split shops');
    is(engine.centsToText(split.total), expect.split.total, label + 'split total');
    if (expect.split.saving === null) {
      is(split.saving_vs_best_single, null, label + 'split saving is not compared');
    } else {
      is(engine.centsToText(split.saving_vs_best_single), expect.split.saving,
         label + 'split saving');
    }
    is(split.assignments.map((row) => [row.item, row.shop, row.line_total]),
       expect.split.assignments.map((row) => [row.item, row.shop, row.line_total]),
       label + 'split assignments');
  }
}

// The page must show the same numbers the command line prints.
const sampleBook = sample.SAMPLE_BOOK;
const sampleBasket = sample.SAMPLE_BASKET;
const sampleSplit = engine.splitBasket(sampleBook, sampleBasket, 2);
is(engine.centsToText(sampleSplit.total), '326.00', 'sample split total');
is(engine.centsToText(sampleSplit.saving_vs_best_single), '17.50', 'sample split saving');
is(sampleSplit.shops, ['سوق الخضار', 'كارفور'], 'sample split shops');
const sampleCompare = engine.compareBasket(sampleBook, sampleBasket);
is(sampleCompare.cheapest, 'بقالة الحاج سيد', 'sample cheapest shop');
is(engine.centsToText(sampleCompare.cheapest_total), '343.50', 'sample cheapest total');

// A line whose unit no shop quotes is reported, not quietly priced.
const wrongUnit = engine.splitBasket(sampleBook,
  [{ item: 'أرز', quantity: '1', unit: 'cup' }], 2);
is(typeof wrongUnit.error, 'string', 'a unit nobody quotes is refused');

// An item that is not in the book at all is refused by name.
let refused = null;
try {
  engine.compareBasket(sampleBook, [{ item: 'قهوة', quantity: '1', unit: 'kg' }]);
} catch (error) {
  refused = error.message;
}
is(/no price anywhere/.test(refused || ''), true, 'an unknown item is refused');

// Half a piastre at the line rounds up, the same as the Python engine.
is(engine.centsToText(engine.lineCostCents('0.005', '1')), '0.01', 'half a piastre rounds up');
is(engine.centsToText(engine.lineCostCents('399.99', '1.5')), '599.99', 'a decimal quantity is exact');
is(engine.centsToText(engine.lineCostCents('0.10', '3')), '0.30', 'no floating point drift');

// The embedded page data must be the same price list the command line reads.
const fs = require('fs');
const realBook = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'example-prices.json'), 'utf8'));
is(sampleBook, realBook.prices, 'docs/sample-data.js matches data/example-prices.json');
const realBasket = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'example-basket.json'), 'utf8'));
is(sampleBasket, realBasket.lines, 'docs/sample-data.js matches data/example-basket.json');

console.log('browser engine: ' + checks + ' checks passed');

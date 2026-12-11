/* The browser version of the price book.

   It follows the same rules as the Python package in ../pricebook:
   amounts are compared as whole piastres (2 decimals, half-up, never floats),
   a basket line only matches a price quoted in the same unit, and the split is
   chosen by trying every combination of shops.  The page uses these functions;
   tests/test_pricebook_js.js checks them without a browser. */
'use strict';

// ---------------------------------------------------------------- decimals
// A decimal is {value: BigInt, scale: int} meaning value / 10^scale.

function parseDecimal(text, what) {
  const raw = String(text).trim();
  const match = /^([+-]?)(\d+)(?:\.(\d+))?$/.exec(raw);
  if (!match) {
    throw new Error((what || 'value') + ': "' + raw + '" is not a decimal number');
  }
  const frac = match[3] || '';
  const digits = BigInt(match[2] + frac);
  return { value: match[1] === '-' ? -digits : digits, scale: frac.length };
}

function alignTo(dec, scale) {
  return dec.scale === scale ? dec.value : dec.value * 10n ** BigInt(scale - dec.scale);
}

function multiplyDec(a, b) {
  return { value: a.value * b.value, scale: a.scale + b.scale };
}

function compareDec(a, b) {
  const scale = Math.max(a.scale, b.scale);
  const left = alignTo(a, scale);
  const right = alignTo(b, scale);
  return left < right ? -1 : left > right ? 1 : 0;
}

function roundToCents(dec) {
  if (dec.scale === 2) return dec.value;
  if (dec.scale < 2) return dec.value * 10n ** BigInt(2 - dec.scale);
  const divisor = 10n ** BigInt(dec.scale - 2);
  const negative = dec.value < 0n;
  const abs = negative ? -dec.value : dec.value;
  let whole = abs / divisor;
  if ((abs % divisor) * 2n >= divisor) whole += 1n;
  return negative ? -whole : whole;
}

function centsToText(cents) {
  const negative = cents < 0n;
  const abs = negative ? -cents : cents;
  const whole = (abs / 100n).toString();
  const frac = (abs % 100n).toString().padStart(2, '0');
  return (negative ? '-' : '') + whole + '.' + frac;
}

function textToCents(text, what) {
  return roundToCents(parseDecimal(text, what));
}

// A price quoted at "12.345" is rounded to the piastre once, at the line.
function lineCostCents(unitPrice, quantity) {
  return roundToCents(multiplyDec(parseDecimal(unitPrice, 'unit price'),
                                 parseDecimal(quantity, 'quantity')));
}

function sumCents(list) {
  let total = 0n;
  for (const cents of list) total += cents;
  return total;
}

// ------------------------------------------------------------- validation
function compareText(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

function validatePrice(entry, where) {
  for (const field of ['item', 'shop', 'unit']) {
    if (typeof entry[field] !== 'string' || !entry[field].trim()) {
      throw new Error(where + '.' + field + ' must be a non-empty string');
    }
  }
  const amount = parseDecimal(entry.price, where + '.price');
  if (compareDec(amount, { value: 0n, scale: 0 }) < 0) {
    throw new Error(where + '.price must not be negative, got ' + entry.price);
  }
}

function validateBook(book) {
  if (!Array.isArray(book) || book.length === 0) {
    throw new Error('The price book is empty; add at least one price first.');
  }
  book.forEach((entry, index) => validatePrice(entry, 'prices[' + index + ']'));
}

function itemNames(book) {
  return [...new Set(book.map((p) => p.item))].sort(compareText);
}

function shopNames(book) {
  return [...new Set(book.map((p) => p.shop))].sort(compareText);
}

function normaliseUnit(unit) {
  return String(unit).trim().toLowerCase();
}

function validateBasket(book, basket) {
  const known = new Set(itemNames(book));
  basket.forEach((line, index) => {
    const where = 'Basket line ' + (index + 1) + ' ("' + line.item + '")';
    if (typeof line.item !== 'string' || !line.item.trim()) {
      throw new Error('Basket line ' + (index + 1) + ' item must be a non-empty string');
    }
    if (typeof line.unit !== 'string' || !line.unit.trim()) {
      throw new Error(where + ' has an empty unit.');
    }
    const quantity = parseDecimal(line.quantity, where + ' quantity');
    if (compareDec(quantity, { value: 0n, scale: 0 }) < 0) {
      throw new Error(where + ' has a negative quantity.');
    }
    if (!known.has(line.item)) {
      throw new Error(where + ': item has no price anywhere in the book.');
    }
  });
}

// --------------------------------------------------------------- analysis
function cheapestByItem(book) {
  validateBook(book);
  const grouped = new Map();
  for (const price of book) {
    const key = price.item + '\u0000' + normaliseUnit(price.unit);
    if (!grouped.has(key)) grouped.set(key, []);
    grouped.get(key).push(price);
  }
  // Grouped by item *and* unit: a price per 500g is not a cheaper price than
  // a price per kg, it is a different question.
  const rows = [];
  for (const key of [...grouped.keys()].sort(compareText)) {
    const prices = grouped.get(key);
    let lowest = prices[0];
    for (const price of prices) {
      if (compareDec(parseDecimal(price.price), parseDecimal(lowest.price)) < 0) lowest = price;
    }
    const tiedPrices = prices.filter(
      (p) => compareDec(parseDecimal(p.price), parseDecimal(lowest.price)) === 0);
    let winner = tiedPrices[0];
    for (const price of tiedPrices) {
      if (compareText(price.shop, winner.shop) < 0) winner = price;
    }
    const tiedWith = [...new Set(tiedPrices.map((p) => p.shop))]
      .filter((shop) => shop !== winner.shop)
      .sort(compareText);
    rows.push({
      item: winner.item,
      unit: winner.unit,
      shop: winner.shop,
      unit_price: centsToText(roundToCents(parseDecimal(winner.price))),
      tied_with: tiedWith,
    });
  }
  return rows;
}

function compareBasket(book, basket) {
  validateBook(book);
  validateBasket(book, basket);
  const wanted = basket.filter((line) => parseDecimal(line.quantity).value !== 0n);

  const shopResults = shopNames(book).map((shop) => {
    const costs = [];
    const missing = [];
    const incompatible = [];
    for (const line of wanted) {
      const atShop = book.filter((p) => p.shop === shop && p.item === line.item);
      const matching = atShop.filter(
        (p) => normaliseUnit(p.unit) === normaliseUnit(line.unit));
      if (matching.length) {
        let best = matching[0];
        for (const price of matching) {
          if (compareDec(parseDecimal(price.price), parseDecimal(best.price)) < 0) best = price;
        }
        costs.push(lineCostCents(best.price, line.quantity));
      } else if (atShop.length) {
        incompatible.push(line.item);
      } else {
        missing.push(line.item);
      }
    }
    return {
      shop: shop,
      complete: missing.length === 0 && incompatible.length === 0,
      total: sumCents(costs),
      missing: missing,
      incompatible: incompatible,
    };
  });

  const complete = shopResults
    .filter((result) => result.complete)
    .sort((a, b) => (a.total < b.total ? -1 : a.total > b.total ? 1 : compareText(a.shop, b.shop)));
  // An empty basket makes every shop "complete" at 0.00; naming one of them
  // cheapest would answer a question nobody asked.
  const cheapest = complete.length && wanted.length ? complete[0] : null;

  return {
    shops: shopResults,
    complete: complete,
    cheapest: cheapest ? cheapest.shop : null,
    cheapest_total: cheapest ? cheapest.total : null,
  };
}

function combinations(list, size) {
  if (size === 0) return [[]];
  const out = [];
  list.forEach((value, index) => {
    for (const rest of combinations(list.slice(index + 1), size - 1)) {
      out.push([value].concat(rest));
    }
  });
  return out;
}

function splitBasket(book, basket, maxShops) {
  validateBook(book);
  validateBasket(book, basket);
  const limit = maxShops === undefined ? 2 : maxShops;
  if (!Number.isInteger(limit) || limit < 1 || limit > 3) {
    throw new Error('max_shops must be between 1 and 3, got ' + limit);
  }
  const wanted = basket.filter((line) => parseDecimal(line.quantity).value !== 0n);
  if (wanted.length === 0) {
    return { assignments: [], shops: [], total: 0n, saving_vs_best_single: null };
  }

  const shops = shopNames(book);
  const options = [];
  const unsupported = [];
  for (const line of wanted) {
    const usable = book.filter(
      (p) => p.item === line.item && normaliseUnit(p.unit) === normaliseUnit(line.unit));
    if (usable.length === 0 && !unsupported.includes(line.item)) unsupported.push(line.item);
    options.push(usable);
  }
  if (unsupported.length) {
    return { error: 'No shop can supply: ' + unsupported.join(', ') };
  }

  let best = null;
  for (let size = 1; size <= Math.min(limit, shops.length); size += 1) {
    for (const group of combinations(shops, size)) {
      const assignments = [];
      const lineShops = [];
      const costs = [];
      let feasible = true;
      wanted.forEach((line, index) => {
        const candidates = options[index].filter((p) => group.includes(p.shop));
        if (candidates.length === 0) {
          feasible = false;
          return;
        }
        let winner = candidates[0];
        for (const price of candidates) {
          const diff = compareDec(parseDecimal(price.price), parseDecimal(winner.price));
          if (diff < 0 || (diff === 0 && compareText(price.shop, winner.shop) < 0)) winner = price;
        }
        const cost = lineCostCents(winner.price, line.quantity);
        assignments.push({
          item: line.item,
          quantity: String(line.quantity),
          unit: line.unit,
          shop: winner.shop,
          line_total: centsToText(cost),
        });
        lineShops.push(winner.shop);
        costs.push(cost);
      });
      if (!feasible) continue;

      const total = sumCents(costs);
      const usedShops = [...new Set(lineShops)].sort(compareText);
      // Fewer shops first at an equal total, so a tie never sends anyone to a
      // second shop for nothing.
      const key = [total, BigInt(usedShops.length), usedShops.join('\u0000'), lineShops.join('\u0000')];
      const better =
        best === null ||
        key[0] < best.key[0] ||
        (key[0] === best.key[0] && key[1] < best.key[1]) ||
        (key[0] === best.key[0] && key[1] === best.key[1] && compareText(key[2], best.key[2]) < 0) ||
        (key[0] === best.key[0] && key[1] === best.key[1] && key[2] === best.key[2] &&
         compareText(key[3], best.key[3]) < 0);
      if (better) best = { key, assignments, shops: usedShops, total };
    }
  }

  if (best === null) {
    const names = [...new Set(basket.map((line) => line.item))];
    return { error: 'No shop combination can supply: ' + names.join(', ') };
  }

  const comparison = compareBasket(book, basket);
  const single = comparison.cheapest_total;
  const saving = single === null ? null : (single > best.total ? single - best.total : 0n);

  return {
    assignments: best.assignments,
    shops: best.shops,
    total: best.total,
    saving_vs_best_single: saving,
  };
}

const engine = {
  parseDecimal,
  lineCostCents,
  centsToText,
  textToCents,
  itemNames,
  shopNames,
  cheapestByItem,
  compareBasket,
  splitBasket,
};

if (typeof module !== 'undefined' && module.exports) {
  module.exports = engine;
}

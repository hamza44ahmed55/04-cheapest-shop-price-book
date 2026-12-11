/* Page wiring: the basket, the shop comparison and the cheapest split.
   All the arithmetic lives in pricebook.js. */
'use strict';

const TEXT = {
  ar: {
    title: 'دفتر أسعار السوق',
    subtitle: 'نفس الأغراض بأسعار مختلفة في كل محل. اكتب اللي هتشتريه وشوف مين أرخص، وأرخص توزيع لو هتقسم بين محلين.',
    basket: 'السلّة',
    add: 'أضف',
    compare: 'إجمالي كل محل',
    split: 'أرخص توزيع',
    foot: 'الأسعار هنا مثال توضيحي فقط، مش أسعار حقيقية.',
    complete: 'كامل',
    missing: 'ناقص: ',
    incompatible: 'وحدة مختلفة: ',
    cheapest: 'أرخص محل كامل',
    noComplete: 'مفيش محل عنده كل حاجة في السلّة',
    saving: 'توفير',
    shopsUsed: 'محل',
    total: 'الإجمالي',
    shopCount: (n) => (n === 1 ? 'محل واحد' : n === 2 ? 'محلين' : n + ' محلات'),
    noSingle: 'مفيش محل واحد عنده السلة كاملة، فمفيش مقارنة توفير.',
    noSupply: 'مفيش محل عنده: ',
    unit: 'الوحدة',
    badQty: 'الكمية لازم تكون رقم أكبر من صفر.',
    empty: 'السلّة فاضية.',
    lang: 'EN',
    item: 'الصنف',
    qty: 'الكمية',
  },
  en: {
    title: 'The shop price book',
    subtitle: 'The same groceries cost different amounts in different shops. List what you need, see which shop is cheapest, and the cheapest way to split between shops.',
    basket: 'Basket',
    add: 'Add',
    compare: 'Each shop total',
    split: 'Cheapest split',
    foot: 'These prices are an illustrative example, not real prices.',
    complete: 'complete',
    missing: 'missing: ',
    incompatible: 'different unit: ',
    cheapest: 'Cheapest complete shop',
    noComplete: 'No shop has everything in the basket',
    saving: 'saving',
    shopsUsed: 'shops',
    total: 'Total',
    shopCount: (n) => (n === 1 ? '1 shop' : n + ' shops'),
    noSingle: 'No single shop has the whole basket, so there is nothing to compare a saving against.',
    noSupply: 'No shop stocks: ',
    unit: 'Unit',
    badQty: 'The quantity has to be a number above zero.',
    empty: 'The basket is empty.',
    lang: 'ع',
    item: 'Item',
    qty: 'Quantity',
  },
};

const state = {
  lang: 'ar',
  basket: SAMPLE_BASKET.map((line) => ({ item: line.item, quantity: String(line.quantity), unit: line.unit })),
  maxShops: 2,
};

const $ = (id) => document.getElementById(id);
const T = () => TEXT[state.lang];
// The number is isolated so it stays left-to-right inside an Arabic sentence:
// the amount is read first and the currency after it, in both directions.
const money = (cents) => {
  if (cents === null || cents === undefined) return '-';
  const number = '\u2066' + engine.centsToText(cents) + '\u2069';
  return state.lang === 'ar' ? number + ' ج.م' : 'EGP ' + engine.centsToText(cents);
};

function unitsFor(item) {
  return [...new Set(SAMPLE_BOOK.filter((p) => p.item === item).map((p) => p.unit))].sort();
}

function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  $('title').textContent = T().title;
  $('subtitle').textContent = T().subtitle;
  $('basket-heading').textContent = T().basket;
  $('compare-heading').textContent = T().compare;
  $('split-heading').textContent = T().split;
  $('foot').textContent = T().foot;
  $('lang-btn').textContent = T().lang;
  $('add-btn').textContent = T().add;
  $('item-select').setAttribute('aria-label', T().item);
  $('qty-input').setAttribute('aria-label', T().qty);
  document.title = T().title;
  render();
}

function renderBasket() {
  const host = $('basket');
  host.textContent = '';
  if (state.basket.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'status';
    empty.textContent = T().empty;
    host.appendChild(empty);
    return;
  }
  state.basket.forEach((line, index) => {
    const row = document.createElement('div');
    row.className = 'line';

    const name = document.createElement('span');
    name.className = 'name';
    name.textContent = line.item;
    name.title = line.item;

    const qty = document.createElement('input');
    qty.className = 'qty';
    qty.type = 'number';
    qty.min = '0';
    qty.step = '0.25';
    qty.value = line.quantity;
    qty.setAttribute('aria-label', line.item + ' ' + T().qty);
    qty.addEventListener('input', () => {
      // A half-typed or cleared field keeps the last good number instead of
      // flashing an error under a basket that is momentarily empty.
      const value = qty.value.trim();
      if (!/^\d+(\.\d+)?$/.test(value)) return;
      state.basket[index].quantity = value;
      renderResults();
    });

    const unit = document.createElement('span');
    unit.className = 'unit';
    unit.textContent = line.unit;

    const del = document.createElement('button');
    del.className = 'del';
    del.type = 'button';
    del.textContent = '×';
    del.setAttribute('aria-label', 'remove ' + line.item);
    del.addEventListener('click', () => {
      state.basket.splice(index, 1);
      render();
    });

    row.append(name, qty, unit, del);
    host.appendChild(row);
  });
}

function renderShops(comparison) {
  const host = $('shops');
  host.textContent = '';
  if (state.basket.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'status';
    empty.textContent = T().empty;
    host.appendChild(empty);
    $('answer').textContent = '';
    return;
  }
  for (const row of comparison.shops) {
    const box = document.createElement('div');
    box.className = 'shop' + (row.shop === comparison.cheapest ? ' best' : '');

    const top = document.createElement('div');
    top.className = 'shop-top';
    const name = document.createElement('span');
    name.className = 'shop-name';
    name.textContent = row.shop;
    const total = document.createElement('span');
    total.className = 'amount';
    total.textContent = money(row.total);
    top.append(name, total);
    box.appendChild(top);

    const status = document.createElement('div');
    status.className = 'status' + (row.complete ? '' : ' warn');
    if (row.complete) {
      status.textContent = T().complete;
    } else {
      const parts = [];
      if (row.missing.length) parts.push(T().missing + row.missing.join('، '));
      if (row.incompatible.length) parts.push(T().incompatible + row.incompatible.join('، '));
      status.textContent = parts.join(' · ');
    }
    box.appendChild(status);
    host.appendChild(box);
  }

  const answer = $('answer');
  answer.textContent = '';
  if (comparison.cheapest) {
    const labelLine = document.createElement('div');
    labelLine.className = 'status';
    labelLine.textContent = T().cheapest;
    const shopLine = document.createElement('div');
    shopLine.className = 'big';
    shopLine.textContent = comparison.cheapest;
    const totalLine = document.createElement('div');
    totalLine.className = 'amount';
    totalLine.textContent = money(comparison.cheapest_total);
    answer.append(labelLine, shopLine, totalLine);
  } else {
    const line = document.createElement('div');
    line.className = 'none';
    line.textContent = T().noComplete;
    answer.appendChild(line);
  }
}

function renderSplit() {
  const seg = $('seg');
  seg.textContent = '';
  [1, 2, 3].forEach((count) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = T().shopCount(count);
    button.setAttribute('aria-pressed', String(state.maxShops === count));
    button.addEventListener('click', () => {
      state.maxShops = count;
      render();
    });
    seg.appendChild(button);
  });

  const host = $('split');
  host.textContent = '';
  if (state.basket.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'status';
    empty.textContent = T().empty;
    host.appendChild(empty);
    return;
  }

  let result;
  try {
    result = engine.splitBasket(SAMPLE_BOOK, state.basket, state.maxShops);
  } catch (error) {
    host.appendChild(errorLine(error.message));
    return;
  }
  if (result.error) {
    host.appendChild(errorLine(result.error));
    return;
  }

  for (const shop of result.shops) {
    const group = document.createElement('div');
    group.className = 'group';
    const heading = document.createElement('h3');
    heading.textContent = shop;
    const list = document.createElement('ul');
    let subtotal = 0n;
    for (const row of result.assignments.filter((a) => a.shop === shop)) {
      const li = document.createElement('li');
      const left = document.createElement('span');
      // <bdi> keeps an Arabic item name from reordering the quantity beside it.
      const itemName = document.createElement('bdi');
      itemName.textContent = row.item;
      left.append(itemName, document.createTextNode(' × ' + row.quantity + ' ' + row.unit));
      const right = document.createElement('span');
      right.className = 'amount';
      right.textContent = money(engine.textToCents(row.line_total, 'line total'));
      li.append(left, right);
      list.appendChild(li);
      subtotal += engine.textToCents(row.line_total, 'line total');
    }
    group.append(heading, list);
    const subtotalLine = document.createElement('div');
    subtotalLine.className = 'status';
    subtotalLine.textContent = T().total + ': ' + money(subtotal);
    group.appendChild(subtotalLine);
    host.appendChild(group);
  }

  const total = document.createElement('div');
  total.className = 'big';
  total.textContent = T().total + ' (' + T().shopCount(result.shops.length) + '): ' + money(result.total);
  host.appendChild(total);

  const saving = document.createElement('div');
  saving.className = result.saving_vs_best_single === null ? 'status' : 'save';
  saving.textContent = result.saving_vs_best_single === null
    ? T().noSingle
    : T().saving + ': ' + money(result.saving_vs_best_single);
  host.appendChild(saving);
}

function errorLine(message) {
  // The engine speaks English; the page shows its own words for the one case a
  // visitor can actually reach from the page.
  const bad = document.createElement('p');
  bad.className = 'error';
  const prefix = 'No shop can supply: ';
  bad.textContent = message.startsWith(prefix)
    ? T().noSupply + message.slice(prefix.length)
    : message;
  return bad;
}

function renderResults() {
  let comparison;
  try {
    comparison = engine.compareBasket(SAMPLE_BOOK, state.basket);
  } catch (error) {
    $('shops').textContent = '';
    const bad = document.createElement('p');
    bad.className = 'error';
    bad.textContent = error.message;
    $('shops').appendChild(bad);
    $('answer').textContent = '';
    $('split').textContent = '';
    return;
  }
  renderShops(comparison);
  renderSplit();
}

function render() {
  renderBasket();
  renderResults();
}

function fillUnits() {
  const unitSelect = $('unit-select');
  const item = $('item-select').value;
  unitSelect.textContent = '';
  for (const unit of unitsFor(item)) {
    const option = document.createElement('option');
    option.value = unit;
    option.textContent = unit;
    unitSelect.appendChild(option);
  }
}

function init() {
  // ?lang=en opens the page in English, so a link can pick the language.
  const wanted = new URLSearchParams(window.location.search).get('lang');
  if (wanted === 'en' || wanted === 'ar') state.lang = wanted;
  const select = $('item-select');
  for (const item of engine.itemNames(SAMPLE_BOOK)) {
    const option = document.createElement('option');
    option.value = item;
    option.textContent = item;
    select.appendChild(option);
  }
  fillUnits();
  select.addEventListener('change', fillUnits);
  $('add-btn').addEventListener('click', () => {
    const item = select.value;
    const unit = $('unit-select').value;
    const quantity = $('qty-input').value.trim();
    const note = $('add-note');
    if (!/^\d+(\.\d+)?$/.test(quantity) || Number(quantity) <= 0) {
      note.textContent = T().badQty;
      return;
    }
    note.textContent = '';
    // The same item and unit already in the basket gets more of it, not a
    // second line that looks like a different thing to buy.
    const existing = state.basket.find((line) => line.item === item && line.unit === unit);
    if (existing) {
      existing.quantity = String(Number(existing.quantity) + Number(quantity));
    } else {
      state.basket.push({ item, quantity, unit });
    }
    render();
  });
  $('lang-btn').addEventListener('click', () => {
    state.lang = state.lang === 'ar' ? 'en' : 'ar';
    applyLanguage();
  });
  applyLanguage();
}

document.addEventListener('DOMContentLoaded', init);

"""Plain-text formatting helpers for the price book command line."""
from decimal import Decimal

from pricebook.money import to_money

MAX_WIDTH = 80

LABELS = {
    "en": {
        "item": "Item", "shop": "Shop", "unit": "Unit", "price": "Price",
        "unit_price": "Unit price", "tied": "Tied with", "total": "Total",
        "status": "Status", "complete": "complete", "missing": "missing: ",
        "incompatible": "unit mismatch: ", "quantity": "Qty",
        "line_total": "Line total", "noted_on": "Noted on", "note": "Note",
        "cheapest_complete": "Cheapest complete shop: {shop} ({total})",
        "more": "{shop} costs {diff} more",
        "same_price": "{shop} costs the same",
        "no_complete": "No shop can supply the whole basket.",
        "split_total": "Total ({n}): {total}",
        "one_shop": "1 shop",
        "two_shops": "2 shops",
        "n_shops": "{n} shops",
        "empty_basket": "The basket is empty; nothing to price.",
        "no_single": "No single shop has the whole basket, so there is nothing to compare a split against.",
        "saving": "Saving vs cheapest single shop: {saving}",
        "added": "Added price:",
        "updated": "Updated price:",
        "empty": "(no prices)",
    },
    "ar": {
        "item": "الصنف", "shop": "المحل", "unit": "الوحدة", "price": "السعر",
        "unit_price": "سعر الوحدة", "tied": "بنفس السعر", "total": "الإجمالي",
        "status": "الحالة", "complete": "كامل", "missing": "ناقص: ",
        "incompatible": "وحدة مختلفة: ", "quantity": "الكمية",
        "line_total": "إجمالي البند", "noted_on": "التاريخ", "note": "ملاحظة",
        "cheapest_complete": "أرخص محل كامل: {shop} ({total})",
        "more": "{shop} أغلى بمقدار {diff}",
        "same_price": "{shop} بنفس السعر",
        "no_complete": "لا يوجد محل يوفر السلة كاملة.",
        "split_total": "الإجمالي ({n}): {total}",
        "one_shop": "محل واحد",
        "two_shops": "محلين",
        "n_shops": "{n} محلات",
        "empty_basket": "السلة فاضية، مفيش حاجة نحسبها.",
        "no_single": "مفيش محل واحد عنده السلة كاملة، فمفيش مقارنة نعرف منها التوفير.",
        "saving": "التوفير مقارنة بأرخص محل واحد: {saving}",
        "added": "تمت إضافة السعر:",
        "updated": "تم تحديث السعر:",
        "empty": "(لا توجد أسعار)",
    },
}


def shop_count(lang, n):
    """Readable name for a number of shops: "1 shop", "2 shops" (dual in Arabic)."""
    if n == 1:
        return label(lang, "one_shop")
    if n == 2:
        return label(lang, "two_shops")
    return label(lang, "n_shops", n=n)


def label(lang, key, **kw):
    text = LABELS[lang][key]
    return text.format(**kw) if kw else text


def money(amount, lang):
    if amount is None:
        return "-"
    text = format(to_money(Decimal(amount)), ".2f")
    return f"{text} ج.م" if lang == "ar" else f"EGP {text}"


def plain_number(value):
    if value is None:
        return "-"
    d = Decimal(value).normalize()
    text = format(d, "f")
    return text


def _cut(text, width):
    text = "" if text is None else str(text)
    if len(text) <= width:
        return text
    return text[: max(width - 1, 0)] + "…"


def table(headers, rows, max_width=MAX_WIDTH):
    """Fixed-width table, never wider than max_width columns."""
    cols = len(headers)
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i in range(cols):
            widths[i] = max(widths[i], len(str(row[i] if row[i] is not None else "")))
    sep = 2
    while sum(widths) + sep * (cols - 1) > max_width:
        i = widths.index(max(widths))
        if widths[i] <= 4:
            break
        widths[i] -= 1
    lines = []

    def fmt(row):
        cells = [_cut(row[i], widths[i]).ljust(widths[i]) for i in range(cols)]
        return (" " * sep).join(cells).rstrip()

    lines.append(fmt(headers))
    lines.append((" " * sep).join("-" * w for w in widths))
    for row in rows:
        lines.append(fmt(row))
    return "\n".join(lines)


def to_jsonable(value):
    if isinstance(value, Decimal):
        # Prices are already quantised to the piastre; quantities keep every
        # digit they were written with, so 0.333 is not rounded to 0.33.
        return format(value, "f") if value == value else str(value)
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_jsonable(v) for v in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value

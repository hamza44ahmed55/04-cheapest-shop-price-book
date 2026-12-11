"""Command line for the grocery price book."""
import argparse
import json
import os
import sys
from decimal import Decimal

from pricebook import analysis, store
from pricebook.model import Basket, BasketLine, Price, normalise_unit
from pricebook.money import parse_amount
from pricebook.formatting import label, money, plain_number, shop_count, table, to_jsonable

COMMANDS = ("cheapest", "basket", "split", "add", "list")


class CliError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError(message)


def build_parser():
    p = Parser(prog="price_book.py")
    sub = p.add_subparsers(dest="command", parser_class=Parser)

    def common(sp, out=True):
        sp.add_argument("book")
        if out:
            sp.add_argument("--json", action="store_true")
            sp.add_argument("--lang", default="en", choices=["ar", "en"])

    common(sub.add_parser("cheapest"))
    b = sub.add_parser("basket")
    common(b)
    b.add_argument("--basket", required=True)
    s = sub.add_parser("split")
    common(s)
    s.add_argument("--basket", required=True)
    s.add_argument("--shops", type=int, default=2, choices=[1, 2, 3])
    a = sub.add_parser("add")
    common(a)
    a.add_argument("--item", required=True)
    a.add_argument("--shop", required=True)
    a.add_argument("--unit", required=True)
    a.add_argument("--price", required=True)
    a.add_argument("--noted-on", dest="noted_on")
    a.add_argument("--note")
    common(sub.add_parser("list"))
    return p


def load_book(path):
    if not os.path.isfile(path):
        raise CliError(f"book file not found: {path}")
    try:
        return store.load(path)
    except json.JSONDecodeError as e:
        raise CliError(f"book file is not valid JSON: {path} ({e.msg}, line {e.lineno})")


def load_basket(path):
    if not os.path.isfile(path):
        raise CliError(f"basket file not found: {path}")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise CliError(f"basket file is not valid JSON: {path} ({e.msg}, line {e.lineno})")
    raw = data.get("lines") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        raise CliError(f"basket file has no list of lines: {path}")
    lines = []
    for entry in raw:
        if not isinstance(entry, dict) or not all(k in entry for k in ("item", "quantity", "unit")):
            raise CliError("each basket line needs item, quantity and unit")
        raw_qty = entry["quantity"]
        if isinstance(raw_qty, bool) or isinstance(raw_qty, float):
            raise CliError(
                f"basket line {len(lines) + 1}: quantity must be a decimal string "
                f'such as "1.5", not a JSON {type(raw_qty).__name__}'
            )
        qty = parse_amount(str(raw_qty), "quantity")
        lines.append(BasketLine(entry["item"], qty, entry["unit"]))
    return lines


def book_prices(book):
    """A copy of the book's prices, so an append cannot touch the loaded list."""
    return list(book)


def price_dict(p):
    return {"item": p.item, "shop": p.shop, "unit": p.unit, "price": p.price,
            "noted_on": getattr(p, "noted_on", None), "note": getattr(p, "note", None)}


def emit_json(data):
    print(json.dumps(to_jsonable(data), ensure_ascii=False, indent=2))


def cmd_cheapest(args):
    cheapest = analysis.cheapest_by_item(load_book(args.book))
    if args.json:
        return emit_json(cheapest)
    L = args.lang
    rows = [[r["item"], r["shop"], money(r["unit_price"], L), r["unit"],
             ", ".join(r.get("tied_with") or [])] for r in cheapest]
    print(table([label(L, "item"), label(L, "shop"), label(L, "unit_price"),
                 label(L, "unit"), label(L, "tied")], rows))


def cmd_basket(args):
    book = load_book(args.book)
    basket = load_basket(args.basket)
    result = analysis.compare_basket(book, basket)
    if args.json:
        return emit_json(result)
    L = args.lang
    if not [line for line in basket if line.quantity != 0]:
        print(label(L, "empty_basket"))
        return
    rows = []
    for s in result["shops"]:
        if s["complete"]:
            status = label(L, "complete")
        else:
            parts = []
            if s.get("missing"):
                parts.append(label(L, "missing") + ", ".join(s["missing"]))
            if s.get("incompatible"):
                parts.append(label(L, "incompatible") + ", ".join(s["incompatible"]))
            status = "; ".join(parts)
        rows.append([s["shop"], money(s["total"], L), status])
    print(table([label(L, "shop"), label(L, "total"), label(L, "status")], rows))
    cheapest = result.get("cheapest")
    if not cheapest:
        print(label(L, "no_complete"))
        return
    best = result["cheapest_total"]
    others = []
    for s in result["shops"]:
        if not s["complete"] or s["shop"] == cheapest:
            continue
        gap = Decimal(s["total"]) - Decimal(best)
        # A shop that costs exactly the same is tied, not "0.00 more".
        others.append(label(L, "same_price", shop=s["shop"]) if gap == 0
                      else label(L, "more", shop=s["shop"], diff=money(gap, L)))
    line = label(L, "cheapest_complete", shop=cheapest, total=money(best, L))
    if others:
        line += "; " + "; ".join(others)
    print(line)


def cmd_split(args):
    book = load_book(args.book)
    result = analysis.split_basket(book, load_basket(args.basket), max_shops=args.shops)
    if "error" in result:
        raise ValueError(result["error"])
    if args.json:
        return emit_json(result)
    L = args.lang
    rows = [[a["item"], plain_number(a["quantity"]), a["unit"], a["shop"],
             money(a["line_total"], L)] for a in result["assignments"]]
    print(table([label(L, "item"), label(L, "quantity"), label(L, "unit"),
                 label(L, "shop"), label(L, "line_total")], rows))
    n = len(result.get("shops") or [])
    print(label(L, "split_total", n=shop_count(L, n), total=money(result["total"], L)))
    saving = result.get("saving_vs_best_single")
    if saving is None:
        print(label(L, "no_single"))
    else:
        print(label(L, "saving", saving=money(saving, L)))


def price_table(prices, L):
    rows = [[p.item, p.shop, p.unit, money(p.price, L),
             str(p.noted_on) if getattr(p, "noted_on", None) else "",
             getattr(p, "note", None) or ""] for p in prices]
    return table([label(L, "item"), label(L, "shop"), label(L, "unit"), label(L, "price"),
                  label(L, "noted_on"), label(L, "note")], rows)


def cmd_add(args):
    book = load_book(args.book)
    try:
        amount = parse_amount(args.price, "price")
    except ValueError as e:
        raise CliError(f"invalid --price {args.price!r}: {e}")
    price = Price(args.item, args.shop, args.unit, amount, noted_on=args.noted_on, note=args.note)
    prices = book_prices(book)
    # One current price per item, shop and unit: a new quote replaces the old one
    # instead of leaving two rows that disagree about the same shelf.
    kept = [p for p in prices
            if not (p.item == price.item and p.shop == price.shop
                    and normalise_unit(p.unit) == normalise_unit(price.unit))]
    replaced = len(kept) != len(prices)
    kept.append(price)
    store.save(kept, args.book)
    if args.json:
        return emit_json(price_dict(price))
    print(label(args.lang, "updated" if replaced else "added"))
    print(price_table([price], args.lang))


def cmd_list(args):
    prices = book_prices(load_book(args.book))
    if args.json:
        return emit_json([price_dict(p) for p in prices])
    if not prices:
        print(label(args.lang, "empty"))
        return
    print(price_table(prices, args.lang))


HANDLERS = {"cheapest": cmd_cheapest, "basket": cmd_basket, "split": cmd_split,
            "add": cmd_add, "list": cmd_list}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if argv and argv[0] in ("-h", "--help", "help"):
            print("usage: price_book.py <command> <book.json> [options]")
            print("commands: " + ", ".join(COMMANDS))
            print('run "price_book.py <command> --help" for the options of one command')
            return 0
        if not argv:
            raise CliError("no command given (use one of: " + ", ".join(COMMANDS) + ")")
        if argv[0] not in COMMANDS:
            raise CliError(f"unknown command: {argv[0]} (use one of: " + ", ".join(COMMANDS) + ")")
        args = build_parser().parse_args(argv)
        HANDLERS[args.command](args)
        return 0
    except CliError as e:
        msg = str(e)
    except ValueError as e:
        msg = str(e)
    except OSError as e:
        msg = f"cannot access file: {e.filename or e}"
    except Exception as e:  # never a traceback
        msg = f"unexpected error: {e}"
    print(f"error: {' '.join(msg.split())}", file=sys.stderr)
    return 2

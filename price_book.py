#!/usr/bin/env python3
"""Entry point: python3 price_book.py <command> <book.json> [options]"""
import sys

from pricebook.cli import main

if __name__ == "__main__":
    sys.exit(main())

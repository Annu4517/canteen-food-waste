"""Part A: clean the canteen's orders and answer the manager's questions.

Each function does what its docstring says. Standard library only.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")

# (exact shape, strptime format). The shape check is needed because strptime also accepts "2026-8-1 9:5".
TIMESTAMP_FORMATS = (
    (re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}"), "%Y-%m-%d %H:%M"),
    (re.compile(r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}"), "%d/%m/%Y %H:%M"),
)


def load_menu(path: str | Path) -> dict[str, dict]:
    """The menu as {item: {"category": str, "price": float}}. Done for you."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path: str | Path) -> list[dict]:
    """Every row of the raw orders CSV as a dict of strings (keys = the CSV's header), in file order."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _parse_timestamp(text: str) -> datetime | None:
    """The date and time in either of the two accepted formats, or None."""
    for shape, fmt in TIMESTAMP_FORMATS:
        if shape.fullmatch(text):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:  # right shape, impossible date such as 32/13/2026
                return None
    return None


def _parse_qty(text: str) -> int | None:
    """A whole number above 0, or None."""
    text = text.strip()
    if not re.fullmatch(r"[0-9]+", text):
        return None
    return int(text) or None


def _name_key(name: str) -> str:
    """A name with capitals and extra spaces removed, used to match it against the menu."""
    return " ".join(name.split()).casefold()


def clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]:
    """The orders you can trust, in file order. For each raw row:

    - an order_id seen before is a duplicate: keep only the first;
    - the timestamp is "YYYY-MM-DD HH:MM" or "DD/MM/YYYY HH:MM"; anything else: drop the row;
    - qty must be a whole number above 0, else drop the row;
    - the item name may have extra spaces or odd capitals ("  SAMOSA", "vada  pav"): tidy it to the menu's name
      (single spaces, Title Case); an item not on the menu: drop the row;
    - payment is cash, upi or card in any case, with spaces around it: store it lower case; anything else: drop;
    - ignore the raw price column: the price is the menu's.

    Each clean order is a dict with exactly these keys:
    {"order_id": str, "ts": datetime, "student_id": str, "item": str, "qty": int, "payment": str, "price": float}
    """
    menu_names = {_name_key(name): name for name in menu}
    seen_ids: set[str] = set()
    orders = []
    for row in rows:
        order_id = row["order_id"]
        if order_id in seen_ids:
            continue
        seen_ids.add(order_id)

        ts = _parse_timestamp(row["timestamp"])
        qty = _parse_qty(row["qty"])
        item = menu_names.get(_name_key(row["item"]))
        payment = row["payment"].strip().lower()
        if ts is None or qty is None or item is None or payment not in PAYMENTS:
            continue

        orders.append({"order_id": order_id, "ts": ts, "student_id": row["student_id"], "item": item,
                       "qty": qty, "payment": payment, "price": menu[item]["price"]})
    return orders


def total_revenue(orders: list[dict]) -> float:
    """The money taken: the sum of qty * price, rounded to 2 decimals."""
    return round(float(sum(o["qty"] * o["price"] for o in orders)), 2)


def top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]:
    """The n items sold most, as (item, total quantity), most first; a tie goes in alphabetical order."""
    sold: Counter[str] = Counter()
    for o in orders:
        sold[o["item"]] += o["qty"]
    return sorted(sold.items(), key=lambda pair: (-pair[1], pair[0]))[:n]


def busiest_hour(orders: list[dict]) -> int:
    """The hour of the day (0-23) with the most orders (count orders, not quantity); a tie gives the earlier hour."""
    per_hour = Counter(o["ts"].hour for o in orders)
    return min(per_hour, key=lambda hour: (-per_hour[hour], hour))


def revenue_by_day(orders: list[dict]) -> dict[str, float]:
    """Money taken per day as {"YYYY-MM-DD": revenue rounded to 2 decimals}, in date order."""
    by_day: dict[str, list[dict]] = {}
    for o in orders:
        by_day.setdefault(o["ts"].strftime("%Y-%m-%d"), []).append(o)
    return {day: total_revenue(by_day[day]) for day in sorted(by_day)}

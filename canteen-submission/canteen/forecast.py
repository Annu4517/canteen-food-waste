"""Part D: forecast how much of each item the canteen will sell, and turn it into a cooking plan.

Method (compared with others in RESEARCH.md): the average daily sales of each item over the last 28 days,
scaled up or down by how busy that weekday usually is.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

RECENT_DAYS = 28  # how far back we look for the current level of each item


def _daily_sales(orders: list[dict]) -> dict[date, dict[str, int]]:
    """Quantity sold per item for every day from the first to the last order. A day with no orders is empty."""
    sold: defaultdict[date, defaultdict[str, int]] = defaultdict(lambda: defaultdict(int))
    for o in orders:
        sold[o["ts"].date()][o["item"]] += o["qty"]
    first, last = min(sold), max(sold)
    every_day = (first + timedelta(days=k) for k in range((last - first).days + 1))
    return {day: dict(sold.get(day, {})) for day in every_day}


def _weekday_factors(history: dict[date, dict[str, int]]) -> dict[int, float]:
    """How busy each weekday (0 = Monday) is compared with an average day: 1.2 means 20% busier."""
    totals = {day: sum(items.values()) for day, items in history.items()}
    average = sum(totals.values()) / len(totals)
    factors = {}
    for weekday in range(7):
        same = [total for day, total in totals.items() if day.weekday() == weekday]
        factors[weekday] = sum(same) / len(same) / average if same else 1.0
    return factors


def _recent_average(history: dict[date, dict[str, int]], items: list[str]) -> dict[str, float]:
    """Average quantity per day of each item over the last RECENT_DAYS days."""
    recent = list(history.values())[-RECENT_DAYS:]
    return {item: sum(day.get(item, 0) for day in recent) / len(recent) for item in items}


def forecast(orders: list[dict], days: int = 7) -> dict[str, dict[str, int]]:
    """Predict how many of each item will be sold on each of the `days` days after the last order date.

    `orders` are clean orders (what Part A's clean() returns). Return
    {"YYYY-MM-DD": {item: quantity, ...}, ...} with:

    - exactly `days` dates: the day after the last order date, the day after that, and so on, in date order;
    - every item that appears in `orders`, on every date;
    - each quantity a whole number (int), 0 or more.

    A day between the first and last order date with no orders counts as 0 sold.
    With no orders at all there is no last date, so the result is empty.
    """
    if not orders:
        return {}
    history = _daily_sales(orders)
    items = sorted({o["item"] for o in orders})
    level = _recent_average(history, items)
    factors = _weekday_factors(history)
    last = max(history)

    result = {}
    for ahead in range(1, days + 1):
        day = last + timedelta(days=ahead)
        result[day.isoformat()] = {item: round(level[item] * factors[day.weekday()]) for item in items}
    return result


def cooking_plan(fc: dict[str, dict[str, int]]) -> list[str]:
    """One line per item for the cook, items in alphabetical order.

    `fc` is what forecast() returns. Each line starts with "<item>: cook <total> over the next <n> days", where
    <total> is the sum of that item's forecast and <n> is the number of dates in `fc`. After that, add anything that
    helps the cook, for example the busiest day:
    "Samosa: cook 84 over the next 7 days, most on Wed 2026-09-16 (16)"
    """
    lines = []
    for item in sorted({item for day in fc.values() for item in day}):
        per_day = {day: fc[day].get(item, 0) for day in sorted(fc)}
        total = sum(per_day.values())
        line = f"{item}: cook {total} over the next {len(fc)} days"
        if total:
            busiest = max(per_day, key=per_day.get)  # a tie gives the earlier date
            line += f", most on {date.fromisoformat(busiest):%a} {busiest} ({per_day[busiest]})"
        lines.append(line)
    return lines


def mae(fc: dict[str, dict[str, int]], actual: dict[str, dict[str, int]]) -> float:
    """Mean absolute error: the average of |forecast - actual| over every (date, item) in `actual`. Done for you.

    A date or item missing from `fc` counts as a forecast of 0. Lower is better.
    """
    errors = [abs(fc.get(d, {}).get(i, 0) - q) for d in actual for i, q in actual[d].items()]
    return sum(errors) / len(errors)

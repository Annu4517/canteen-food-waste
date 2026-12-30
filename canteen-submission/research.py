"""Compares forecasting methods on held-back weeks. The numbers in RESEARCH.md come from here.

    python research.py
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np

from canteen.analysis import clean, load_menu, load_orders
from canteen.forecast import forecast, mae

ROOT = Path(__file__).resolve().parent
TEST_WEEKS = 5  # each of the last 5 weeks is hidden in turn


def daily_table(orders: list[dict]) -> tuple[list[date], list[str], np.ndarray]:
    """All dates, all items, and a (dates x items) table of quantities sold."""
    first = min(o["ts"] for o in orders).date()
    last = max(o["ts"] for o in orders).date()
    days = [first + timedelta(days=k) for k in range((last - first).days + 1)]
    items = sorted({o["item"] for o in orders})
    table = np.zeros((len(days), len(items)))
    for o in orders:
        table[(o["ts"].date() - first).days, items.index(o["item"])] += o["qty"]
    return days, items, table


# Each method below takes the past (days x items) and returns the next 7 days (7 x items).
# Row k of the past has the same weekday as row k + 7.

def last_week(past: np.ndarray) -> np.ndarray:
    return past[-7:]


def weekday_average(past: np.ndarray) -> np.ndarray:
    return np.array([past[(len(past) + i) % 7::7].mean(axis=0) for i in range(7)])


def weekday_factors(past: np.ndarray) -> np.ndarray:
    """How busy each of the next 7 weekdays is compared with an average day."""
    return weekday_average(past).sum(axis=1) / past.sum(axis=1).mean()


def moving_average_14(past: np.ndarray) -> np.ndarray:
    return np.outer(weekday_factors(past), past[-14:].mean(axis=0))


def regression(past: np.ndarray) -> np.ndarray:
    """A straight-line trend plus one level per weekday, fitted by least squares (works per column)."""
    t = np.arange(len(past) + 7)
    design = np.column_stack([t] + [(t % 7 == k).astype(float) for k in range(7)])
    coefficients = np.linalg.lstsq(design[:len(past)], past, rcond=None)[0]
    return design[len(past):] @ coefficients


def regression_on_total(past: np.ndarray) -> np.ndarray:
    """Regression on the canteen's total sales, split between items by each item's share."""
    return np.outer(regression(past.sum(axis=1)), past.sum(axis=0) / past.sum())


METHODS = {
    "Last week's same day": last_week,
    "Same-weekday average": weekday_average,
    "14-day average x weekday": moving_average_14,
    "Regression per item": regression,
    "Regression on total x share": regression_on_total,
}
CHOSEN = "28-day average x weekday"


def as_forecast(rows: np.ndarray, days: list[date], items: list[str]) -> dict[str, dict[str, int]]:
    """A (days x items) table in the dictionary shape that mae() reads, as whole numbers of 0 or more."""
    return {day.isoformat(): {item: max(0, round(float(q))) for item, q in zip(items, row)}
            for day, row in zip(days, rows)}


def main() -> None:
    orders = clean(load_orders(ROOT / "data" / "orders.csv"), load_menu(ROOT / "data" / "menu.csv"))
    days, items, table = daily_table(orders)
    errors: dict[str, list[float]] = {name: [] for name in [*METHODS, CHOSEN]}

    for weeks_back in range(TEST_WEEKS - 1, -1, -1):
        end = len(days) - 7 * weeks_back
        hidden = days[end - 7:end]
        actual = {day.isoformat(): dict(zip(items, map(int, row))) for day, row in zip(hidden, table[end - 7:end])}
        for name, method in METHODS.items():
            errors[name].append(mae(as_forecast(method(table[:end - 7]), hidden, items), actual))
        train = [o for o in orders if o["ts"].date() < hidden[0]]
        errors[CHOSEN].append(mae(forecast(train), actual))

    print(f"Hidden week: {days[-7]} to {days[-1]}")
    print(f"{'Method':30}{'last week':>10}{'average of ' + str(TEST_WEEKS):>14}")
    for name, values in errors.items():
        print(f"{name:30}{values[-1]:10.2f}{np.mean(values):14.2f}")


if __name__ == "__main__":
    main()

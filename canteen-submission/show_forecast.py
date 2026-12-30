"""Prints next week's forecast and the cooking plan.

    python show_forecast.py
"""
from pathlib import Path

from canteen.analysis import clean, load_menu, load_orders
from canteen.forecast import cooking_plan, forecast

ROOT = Path(__file__).resolve().parent


def main() -> None:
    orders = clean(load_orders(ROOT / "data" / "orders.csv"), load_menu(ROOT / "data" / "menu.csv"))
    result = forecast(orders)
    for day, items in result.items():
        print(day, " ".join(f"{name}={qty}" for name, qty in items.items()))
    print()
    print("\n".join(cooking_plan(result)))


if __name__ == "__main__":
    main()

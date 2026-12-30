"""The cases that were easy to get wrong: dates, duplicates, broken values, ties and days with no orders."""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from api.app import app
from canteen.analysis import busiest_hour, clean, revenue_by_day, top_items, total_revenue
from canteen.forecast import cooking_plan, forecast

MENU = {"Samosa": {"category": "Snacks", "price": 15.0}, "Vada Pav": {"category": "Snacks", "price": 20.0}}


def row(order_id="O1", timestamp="2026-08-14 12:05", item="Samosa", qty="1", payment="upi"):
    return {"order_id": order_id, "timestamp": timestamp, "student_id": "S001", "item": item, "qty": qty,
            "price": "15", "payment": payment, "feedback": ""}


def order(day, item="Samosa", qty=1, hour=12):
    return {"order_id": f"{day}-{item}-{hour}", "ts": datetime(2026, 8, day, hour), "student_id": "S001",
            "item": item, "qty": qty, "payment": "upi", "price": MENU[item]["price"]}


@pytest.mark.parametrize("bad", [
    {"timestamp": ""}, {"timestamp": "32/13/2026 25:61"}, {"timestamp": "2026-8-14 12:05"},
    {"timestamp": "08-14-2026 12:05"}, {"qty": ""}, {"qty": "-1"}, {"qty": "0"}, {"qty": "1.5"},
    {"item": "Momos"}, {"payment": "cheque"},
])
def test_broken_rows_are_dropped(bad):
    assert clean([row(**bad)], MENU) == []


def test_messy_name_and_payment_are_tidied():
    [out] = clean([row(item="  vada   PAV ", payment=" CASH ")], MENU)
    assert (out["item"], out["payment"], out["price"]) == ("Vada Pav", "cash", 20.0)


def test_a_repeated_id_is_dropped_even_when_the_first_copy_was_broken():
    assert clean([row(qty="0"), row(qty="2")], MENU) == []


def test_ties_go_to_the_first_name_and_the_earlier_hour():
    orders = [order(1, "Vada Pav", hour=13), order(1, "Samosa", hour=9)]
    assert top_items(orders, 2) == [("Samosa", 1), ("Vada Pav", 1)]
    assert busiest_hour(orders) == 9


def test_revenue_by_day_is_in_date_order():
    orders = [order(3), order(1, qty=2)]
    assert list(revenue_by_day(orders).items()) == [("2026-08-01", 30.0), ("2026-08-03", 15.0)]
    assert total_revenue([]) == 0.0


def test_a_day_with_no_orders_counts_as_zero():
    # 10 sold on 1 August, nothing on the 2nd, 10 on the 3rd: the average is 20 / 3, not 10.
    fc = forecast([order(1, qty=10), order(3, qty=10)], days=2)
    assert list(fc) == ["2026-08-04", "2026-08-05"]
    assert fc["2026-08-04"]["Samosa"] == 7  # a weekday not seen yet counts as an average day


def test_no_orders_gives_an_empty_forecast_and_plan():
    assert forecast([]) == {}
    assert cooking_plan({}) == []


def test_cooking_plan_names_the_earlier_day_in_a_tie():
    fc = {"2026-08-24": {"Samosa": 5}, "2026-08-25": {"Samosa": 5}}
    assert cooking_plan(fc) == ["Samosa: cook 10 over the next 2 days, most on Mon 2026-08-24 (5)"]


def test_api_answers_for_any_capitals_and_404s_off_the_menu():
    client = TestClient(app)
    assert set(client.get("/summary").json()) == {"total_revenue", "busiest_hour", "top_items"}
    assert client.get("/items/vada pav").json()["item"] == "Vada Pav"
    assert client.get("/items/kulfi").json()["qty"] == 0
    assert client.get("/items/pizza").status_code == 404

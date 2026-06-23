import pytest
from food_calc import calculate_food_day, calculate_food_total


def test_all_meals():
    assert calculate_food_day(True, True, True, True) == 80.0


def test_no_lunch():
    assert calculate_food_day(True, False, True, True) == 58.0


def test_dinner_only():
    assert calculate_food_day(False, False, True, False) == 33.0


def test_nothing_checked():
    assert calculate_food_day(False, False, False, False) == 0.0


def test_breakfast_and_incidentals():
    assert calculate_food_day(True, False, False, True) == 25.0


def test_total_two_days():
    entries = [
        {"breakfast": True, "lunch": True, "dinner": True, "incidentals": True},
        {"breakfast": True, "lunch": False, "dinner": True, "incidentals": True},
    ]
    assert calculate_food_total(entries) == 138.0


def test_total_empty():
    assert calculate_food_total([]) == 0.0


def test_custom_meal_rates():
    custom = {"breakfast": 25.0, "lunch": 30.0, "dinner": 40.0, "incidentals": 10.0}
    assert calculate_food_day(True, True, False, False, custom) == pytest.approx(55.0)

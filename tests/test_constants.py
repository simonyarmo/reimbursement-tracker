from constants import MILEAGE_RATE, MEAL_RATES, DEFAULT_ROUTES, DATA_DIR, DB_PATH, RECEIPTS_DIR
from pathlib import Path


def test_mileage_rate():
    assert MILEAGE_RATE == 0.70


def test_meal_rates():
    assert MEAL_RATES["breakfast"] == 20.00
    assert MEAL_RATES["lunch"] == 22.00
    assert MEAL_RATES["dinner"] == 33.00
    assert MEAL_RATES["incidentals"] == 5.00
    assert sum(MEAL_RATES.values()) == 80.00


def test_default_routes():
    assert len(DEFAULT_ROUTES) == 2
    dallas = next(r for r in DEFAULT_ROUTES if "Dallas" in r["label"])
    austin = next(r for r in DEFAULT_ROUTES if "Austin" in r["label"])
    assert dallas["miles"] == 251
    assert austin["miles"] == 153


def test_paths_are_pathlib():
    assert isinstance(DATA_DIR, Path)
    assert isinstance(DB_PATH, Path)
    assert isinstance(RECEIPTS_DIR, Path)
    assert DB_PATH.suffix == ".db"

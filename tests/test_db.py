import pytest
from db import (
    save_trip, save_travel, save_food_entry, save_hotel,
    get_all_trips, get_trip_detail, delete_trip, get_trips_for_period,
    get_settings, save_settings,
)
import constants


def test_save_and_list_trip(tmp_db):
    trip_id = save_trip("2026-06-01", "2026-06-03", tmp_db)
    assert trip_id == 1
    trips = get_all_trips(tmp_db)
    assert len(trips) == 1
    assert trips[0]["start_date"] == "2026-06-01"
    assert trips[0]["end_date"] == "2026-06-03"


def test_trip_totals_in_list(tmp_db):
    trip_id = save_trip("2026-06-01", "2026-06-02", tmp_db)
    save_travel(trip_id, "driving",
                [{"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251}],
                True, 502.0, 0.70, 351.40, tmp_db)
    save_food_entry(trip_id, "2026-06-01", True, True, True, True, 80.0, tmp_db)
    save_food_entry(trip_id, "2026-06-02", True, False, True, True, 58.0, tmp_db)
    save_hotel(trip_id, "Marriott", 189.00, None, True, tmp_db)

    trips = get_all_trips(tmp_db)
    assert trips[0]["travel_total"] == pytest.approx(351.40)
    assert trips[0]["food_total"] == pytest.approx(138.0)
    assert trips[0]["hotel_total"] == pytest.approx(189.00)
    assert trips[0]["grand_total"] == pytest.approx(678.40)


def test_trips_sorted_by_start_date(tmp_db):
    save_trip("2026-07-01", "2026-07-01", tmp_db)
    save_trip("2026-05-01", "2026-05-01", tmp_db)
    save_trip("2026-06-01", "2026-06-01", tmp_db)
    trips = get_all_trips(tmp_db)
    dates = [t["start_date"] for t in trips]
    assert dates == sorted(dates)


def test_get_trip_detail_travel(tmp_db):
    trip_id = save_trip("2026-06-01", "2026-06-01", tmp_db)
    legs = [{"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251}]
    save_travel(trip_id, "driving", legs, False, 251.0, 0.70, 175.70, tmp_db)
    detail = get_trip_detail(trip_id, tmp_db)
    assert detail["travel"]["legs"] == legs
    assert detail["travel"]["roundtrip"] is False
    assert detail["travel"]["total_amt"] == pytest.approx(175.70)


def test_get_trip_detail_food(tmp_db):
    trip_id = save_trip("2026-06-01", "2026-06-01", tmp_db)
    save_food_entry(trip_id, "2026-06-01", True, False, True, True, 58.0, tmp_db)
    detail = get_trip_detail(trip_id, tmp_db)
    assert len(detail["food"]) == 1
    assert detail["food"][0]["lunch"] is False
    assert detail["food"][0]["day_total"] == 58.0


def test_get_trip_detail_hotel(tmp_db):
    trip_id = save_trip("2026-06-01", "2026-06-01", tmp_db)
    save_hotel(trip_id, "Hilton", 150.0, "receipt.jpg", False, tmp_db)
    detail = get_trip_detail(trip_id, tmp_db)
    assert detail["hotel"]["hotel_name"] == "Hilton"
    assert detail["hotel"]["total_cost"] == 150.0
    assert detail["hotel"]["no_receipt"] is False


def test_delete_trip_cascades(tmp_db):
    trip_id = save_trip("2026-06-01", "2026-06-01", tmp_db)
    save_food_entry(trip_id, "2026-06-01", True, True, True, True, 80.0, tmp_db)
    save_hotel(trip_id, None, 100.0, None, True, tmp_db)
    delete_trip(trip_id, tmp_db)
    assert get_all_trips(tmp_db) == []


def test_get_trips_for_period(tmp_db):
    save_trip("2026-05-15", "2026-05-16", tmp_db)
    save_trip("2026-06-01", "2026-06-03", tmp_db)
    save_trip("2026-07-01", "2026-07-02", tmp_db)
    trips = get_trips_for_period("2026-06-01", "2026-06-30", tmp_db)
    assert len(trips) == 1
    assert trips[0]["start_date"] == "2026-06-01"


def test_get_settings_returns_defaults_when_empty(tmp_db):
    s = get_settings(tmp_db)
    assert s["mileage_rate"] == pytest.approx(constants.MILEAGE_RATE)
    assert s["breakfast"]    == pytest.approx(constants.MEAL_RATES["breakfast"])
    assert s["lunch"]        == pytest.approx(constants.MEAL_RATES["lunch"])
    assert s["dinner"]       == pytest.approx(constants.MEAL_RATES["dinner"])
    assert s["incidentals"]  == pytest.approx(constants.MEAL_RATES["incidentals"])


def test_save_and_get_settings(tmp_db):
    save_settings({
        "mileage_rate": 0.75,
        "breakfast": 25.00,
        "lunch": 27.00,
        "dinner": 38.00,
        "incidentals": 6.00,
    }, tmp_db)
    s = get_settings(tmp_db)
    assert s["mileage_rate"] == pytest.approx(0.75)
    assert s["breakfast"]    == pytest.approx(25.00)
    assert s["dinner"]       == pytest.approx(38.00)


def test_save_settings_overwrites_existing(tmp_db):
    save_settings({"mileage_rate": 0.75, "breakfast": 25.0,
                   "lunch": 27.0, "dinner": 38.0, "incidentals": 6.0}, tmp_db)
    save_settings({"mileage_rate": 0.85, "breakfast": 25.0,
                   "lunch": 27.0, "dinner": 38.0, "incidentals": 6.0}, tmp_db)
    assert get_settings(tmp_db)["mileage_rate"] == pytest.approx(0.85)

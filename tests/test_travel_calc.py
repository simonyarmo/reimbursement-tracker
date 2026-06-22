import pytest
from travel_calc import calculate_travel


def test_single_leg_one_way():
    legs = [{"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251}]
    result = calculate_travel(legs, roundtrip=False)
    assert result["total_miles"] == 251
    assert result["total_amt"] == pytest.approx(175.70)


def test_single_leg_roundtrip():
    legs = [{"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251}]
    result = calculate_travel(legs, roundtrip=True)
    assert result["total_miles"] == 502
    assert result["total_amt"] == pytest.approx(351.40)


def test_multicity_two_legs():
    legs = [
        {"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251},
        {"from_city": "Houston, TX", "to_city": "Austin, TX", "miles": 165},
    ]
    result = calculate_travel(legs, roundtrip=False)
    assert result["total_miles"] == 416
    assert result["total_amt"] == pytest.approx(291.20)


def test_custom_rate():
    legs = [{"from_city": "A", "to_city": "B", "miles": 100}]
    result = calculate_travel(legs, roundtrip=False, rate=0.585)
    assert result["total_amt"] == pytest.approx(58.50)


def test_empty_legs():
    result = calculate_travel([], roundtrip=False)
    assert result["total_miles"] == 0
    assert result["total_amt"] == 0.0

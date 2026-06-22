from constants import MILEAGE_RATE


def calculate_travel(legs: list[dict], roundtrip: bool, rate: float = MILEAGE_RATE) -> dict:
    total_miles = sum(leg["miles"] for leg in legs)
    if roundtrip:
        total_miles *= 2
    total_amt = round(total_miles * rate, 2)
    return {"total_miles": total_miles, "total_amt": total_amt}

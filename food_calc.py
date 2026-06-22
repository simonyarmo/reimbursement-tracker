from constants import MEAL_RATES


def calculate_food_day(breakfast: bool, lunch: bool, dinner: bool, incidentals: bool) -> float:
    total = 0.0
    if breakfast:
        total += MEAL_RATES["breakfast"]
    if lunch:
        total += MEAL_RATES["lunch"]
    if dinner:
        total += MEAL_RATES["dinner"]
    if incidentals:
        total += MEAL_RATES["incidentals"]
    return round(total, 2)


def calculate_food_total(entries: list[dict]) -> float:
    return round(sum(
        calculate_food_day(e["breakfast"], e["lunch"], e["dinner"], e["incidentals"])
        for e in entries
    ), 2)

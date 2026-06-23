from constants import MEAL_RATES


def calculate_food_day(
    breakfast: bool,
    lunch: bool,
    dinner: bool,
    incidentals: bool,
    meal_rates: dict | None = None,
) -> float:
    rates = meal_rates if meal_rates is not None else MEAL_RATES
    total = 0.0
    if breakfast:
        total += rates["breakfast"]
    if lunch:
        total += rates["lunch"]
    if dinner:
        total += rates["dinner"]
    if incidentals:
        total += rates["incidentals"]
    return round(total, 2)


def calculate_food_total(entries: list[dict], meal_rates: dict | None = None) -> float:
    return round(sum(
        calculate_food_day(
            e["breakfast"], e["lunch"], e["dinner"], e["incidentals"], meal_rates
        )
        for e in entries
    ), 2)

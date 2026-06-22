from pathlib import Path

MILEAGE_RATE = 0.70

MEAL_RATES = {
    "breakfast": 20.00,
    "lunch": 22.00,
    "dinner": 33.00,
    "incidentals": 5.00,
}

DEFAULT_ROUTES = [
    {"label": "Dallas → Houston", "from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251},
    {"label": "Austin → Houston", "from_city": "Austin, TX", "to_city": "Houston, TX", "miles": 153},
]

DATA_DIR = Path.home() / ".laurel-reimbursements"
DB_PATH = DATA_DIR / "reimbursements.db"
RECEIPTS_DIR = DATA_DIR / "receipts"

# Reimbursement Tracker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a cross-platform PyQt6 desktop app for tracking driving, food, and hotel reimbursements, backed by SQLite with on-demand xlsx export.

**Architecture:** Single QMainWindow with three tabs (New Entry, History, Reports). Business logic is in pure-function modules (travel_calc.py, food_calc.py) that are fully unit-tested. UI widgets are thin wrappers that call these functions and pass data to db.py. SQLite is the source of truth; xlsx is generated on demand via openpyxl.

**Tech Stack:** Python 3.11+, PyQt6 6.6+, openpyxl 3.1+, pytest 8+, pytest-qt 4.4+

## Global Constraints

- Python 3.11+ required
- `pathlib.Path` for all file paths — no hardcoded `/` or `\` separators
- All monetary values stored as REAL (float) in SQLite
- All dates stored as TEXT in ISO 8601 format (YYYY-MM-DD)
- Mileage rate: `$0.70/mile` — always read from `constants.MILEAGE_RATE`
- Meal rates: breakfast $20, lunch $22, dinner $33, incidentals $5 — always read from `constants.MEAL_RATES`
- Cross-platform: no Mac-specific APIs

---

## File Map

| File | Responsibility |
|------|----------------|
| `main.py` | Entry point — init DB/dirs, launch QApplication |
| `constants.py` | All rates, default routes, data directory paths |
| `db.py` | SQLite connection, schema init, all CRUD functions |
| `travel_calc.py` | Pure functions: mileage + reimbursement calculation |
| `food_calc.py` | Pure functions: per-day and total food calculation |
| `ui/__init__.py` | Empty package marker |
| `ui/main_window.py` | QMainWindow with QTabWidget holding 3 tabs |
| `ui/widgets/__init__.py` | Empty package marker |
| `ui/widgets/collapsible_section.py` | Reusable collapsible QWidget with toggle button header |
| `ui/widgets/travel_section.py` | Driving checkbox, route dropdown, roundtrip/multi-city, calculated total |
| `ui/widgets/food_section.py` | Per-day rows with 4 pre-checked meal checkboxes + subtotal |
| `ui/widgets/hotel_section.py` | Hotel name, cost field, receipt image picker, no-receipt waiver |
| `ui/tab_new_entry.py` | Assembles sections + date pickers + Submit button + DB write |
| `ui/tab_history.py` | QTreeWidget of trips sorted by date, expandable rows, delete |
| `ui/tab_reports.py` | Month/year period picker + Generate Report button |
| `export/__init__.py` | Empty package marker |
| `export/xlsx_exporter.py` | Generates 4-sheet xlsx from list of trip dicts |
| `tests/__init__.py` | Empty package marker |
| `tests/conftest.py` | Shared fixtures: tmp_db path |
| `tests/test_constants.py` | Verify all constants have correct values |
| `tests/test_travel_calc.py` | Travel calculation pure function tests |
| `tests/test_food_calc.py` | Food calculation pure function tests |
| `tests/test_db.py` | CRUD operations against tmp SQLite file |
| `tests/test_xlsx_exporter.py` | xlsx sheet structure and cell value verification |

---

### Task 1: Project Scaffold

**Files:**
- Create: `requirements.txt`
- Create: `constants.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `ui/__init__.py`
- Create: `ui/widgets/__init__.py`
- Create: `export/__init__.py`
- Create: `tests/test_constants.py`

**Interfaces:**
- Produces: `constants.MILEAGE_RATE`, `constants.MEAL_RATES`, `constants.DEFAULT_ROUTES`, `constants.DATA_DIR`, `constants.DB_PATH`, `constants.RECEIPTS_DIR` — all subsequent tasks import from here

- [ ] **Step 1: Create directory structure**

```bash
mkdir -p ui/widgets export tests
```

- [ ] **Step 2: Write requirements.txt**

```
PyQt6>=6.6.0
openpyxl>=3.1.0
pytest>=8.0.0
pytest-qt>=4.4.0
```

- [ ] **Step 3: Write constants.py**

```python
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
```

- [ ] **Step 4: Write empty package markers**

Each of these files is empty — just `touch` them or create them with no content:
- `ui/__init__.py`
- `ui/widgets/__init__.py`
- `export/__init__.py`
- `tests/__init__.py`

- [ ] **Step 5: Write tests/conftest.py**

```python
import pytest
import constants


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(constants, "DB_PATH", db_path)
    import db
    db.init_db(db_path)
    return db_path
```

- [ ] **Step 6: Write tests/test_constants.py**

```python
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
```

- [ ] **Step 7: Install dependencies and run tests**

```bash
pip install -r requirements.txt
pytest tests/test_constants.py -v
```

Expected output: 4 tests pass.

---

### Task 2: Business Logic — Travel Calc

**Files:**
- Create: `travel_calc.py`
- Create: `tests/test_travel_calc.py`

**Interfaces:**
- Produces: `calculate_travel(legs: list[dict], roundtrip: bool, rate: float = MILEAGE_RATE) -> dict`
  - Returns: `{"total_miles": float, "total_amt": float}`
  - `legs` items have shape: `{"from_city": str, "to_city": str, "miles": float}`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_travel_calc.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_travel_calc.py -v
```

Expected: `ModuleNotFoundError: No module named 'travel_calc'`

- [ ] **Step 3: Write travel_calc.py**

```python
from constants import MILEAGE_RATE


def calculate_travel(legs: list[dict], roundtrip: bool, rate: float = MILEAGE_RATE) -> dict:
    total_miles = sum(leg["miles"] for leg in legs)
    if roundtrip:
        total_miles *= 2
    total_amt = round(total_miles * rate, 2)
    return {"total_miles": total_miles, "total_amt": total_amt}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_travel_calc.py -v
```

Expected: 5 tests pass.

---

### Task 3: Business Logic — Food Calc

**Files:**
- Create: `food_calc.py`
- Create: `tests/test_food_calc.py`

**Interfaces:**
- Produces:
  - `calculate_food_day(breakfast: bool, lunch: bool, dinner: bool, incidentals: bool) -> float`
  - `calculate_food_total(entries: list[dict]) -> float`
    - `entries` items have keys: `"breakfast"`, `"lunch"`, `"dinner"`, `"incidentals"` (all bool)

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_food_calc.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_food_calc.py -v
```

Expected: `ModuleNotFoundError: No module named 'food_calc'`

- [ ] **Step 3: Write food_calc.py**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_food_calc.py -v
```

Expected: 7 tests pass.

---

### Task 4: Database Layer

**Files:**
- Create: `db.py`
- Create: `tests/test_db.py`

**Interfaces:**
- Consumes: `constants.DB_PATH`, `constants.MILEAGE_RATE`
- Produces (all functions accept optional `db_path: Path = None` for test injection):
  - `init_db(db_path=None)`
  - `save_trip(start_date: str, end_date: str, db_path=None) -> int`
  - `save_travel(trip_id, mode, legs, roundtrip, total_miles, rate, total_amt, db_path=None)`
  - `save_food_entry(trip_id, entry_date, breakfast, lunch, dinner, incidentals, day_total, db_path=None)`
  - `save_hotel(trip_id, hotel_name, total_cost, receipt_file, no_receipt, db_path=None)`
  - `get_all_trips(db_path=None) -> list[dict]` — returns `[{id, start_date, end_date, travel_total, food_total, hotel_total, grand_total}]`
  - `get_trip_detail(trip_id, db_path=None) -> dict` — returns `{id, start_date, end_date, travel: dict|None, food: list[dict], hotel: dict|None}`
  - `delete_trip(trip_id, db_path=None)`
  - `get_trips_for_period(start: str, end: str, db_path=None) -> list[dict]` — returns list of full detail dicts

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_db.py
import pytest
from db import (
    save_trip, save_travel, save_food_entry, save_hotel,
    get_all_trips, get_trip_detail, delete_trip, get_trips_for_period
)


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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_db.py -v
```

Expected: `ModuleNotFoundError: No module named 'db'`

- [ ] **Step 3: Write db.py**

```python
import sqlite3
import json
from pathlib import Path
import constants


def _resolve(db_path) -> Path:
    return Path(db_path) if db_path else constants.DB_PATH


def get_connection(db_path=None) -> sqlite3.Connection:
    path = _resolve(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None):
    with get_connection(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS trips (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                start_date  TEXT NOT NULL,
                end_date    TEXT NOT NULL,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS travel (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id     INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
                mode        TEXT NOT NULL,
                legs        TEXT NOT NULL,
                roundtrip   INTEGER NOT NULL DEFAULT 0,
                total_miles REAL NOT NULL,
                rate        REAL NOT NULL,
                total_amt   REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS food_entries (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id     INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
                entry_date  TEXT NOT NULL,
                breakfast   INTEGER NOT NULL DEFAULT 1,
                lunch       INTEGER NOT NULL DEFAULT 1,
                dinner      INTEGER NOT NULL DEFAULT 1,
                incidentals INTEGER NOT NULL DEFAULT 1,
                day_total   REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS hotel (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id      INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
                hotel_name   TEXT,
                total_cost   REAL NOT NULL,
                receipt_file TEXT,
                no_receipt   INTEGER NOT NULL DEFAULT 0
            );
        """)


def save_trip(start_date: str, end_date: str, db_path=None) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO trips (start_date, end_date) VALUES (?, ?)",
            (start_date, end_date)
        )
        return cur.lastrowid


def save_travel(trip_id: int, mode: str, legs: list, roundtrip: bool,
                total_miles: float, rate: float, total_amt: float, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO travel (trip_id, mode, legs, roundtrip, total_miles, rate, total_amt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (trip_id, mode, json.dumps(legs), int(roundtrip), total_miles, rate, total_amt)
        )


def save_food_entry(trip_id: int, entry_date: str, breakfast: bool, lunch: bool,
                    dinner: bool, incidentals: bool, day_total: float, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO food_entries (trip_id, entry_date, breakfast, lunch, dinner, incidentals, day_total) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (trip_id, entry_date, int(breakfast), int(lunch), int(dinner), int(incidentals), day_total)
        )


def save_hotel(trip_id: int, hotel_name, total_cost: float,
               receipt_file, no_receipt: bool, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO hotel (trip_id, hotel_name, total_cost, receipt_file, no_receipt) "
            "VALUES (?, ?, ?, ?, ?)",
            (trip_id, hotel_name, total_cost, receipt_file, int(no_receipt))
        )


def get_all_trips(db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute("""
            SELECT
                t.id,
                t.start_date,
                t.end_date,
                COALESCE(tr.total_amt, 0.0)        AS travel_total,
                COALESCE(SUM(f.day_total), 0.0)    AS food_total,
                COALESCE(h.total_cost, 0.0)        AS hotel_total,
                COALESCE(tr.total_amt, 0.0)
                    + COALESCE(SUM(f.day_total), 0.0)
                    + COALESCE(h.total_cost, 0.0)  AS grand_total
            FROM trips t
            LEFT JOIN travel      tr ON tr.trip_id = t.id
            LEFT JOIN food_entries f ON f.trip_id  = t.id
            LEFT JOIN hotel        h ON h.trip_id  = t.id
            GROUP BY t.id
            ORDER BY t.start_date ASC
        """).fetchall()
        return [dict(row) for row in rows]


def get_trip_detail(trip_id: int, db_path=None) -> dict:
    with get_connection(db_path) as conn:
        trip = dict(conn.execute(
            "SELECT id, start_date, end_date FROM trips WHERE id = ?", (trip_id,)
        ).fetchone())

        travel_row = conn.execute(
            "SELECT * FROM travel WHERE trip_id = ?", (trip_id,)
        ).fetchone()
        travel = None
        if travel_row:
            travel = dict(travel_row)
            travel["legs"] = json.loads(travel["legs"])
            travel["roundtrip"] = bool(travel["roundtrip"])

        food_rows = conn.execute(
            "SELECT * FROM food_entries WHERE trip_id = ? ORDER BY entry_date", (trip_id,)
        ).fetchall()
        food = []
        for row in food_rows:
            entry = dict(row)
            entry["breakfast"] = bool(entry["breakfast"])
            entry["lunch"] = bool(entry["lunch"])
            entry["dinner"] = bool(entry["dinner"])
            entry["incidentals"] = bool(entry["incidentals"])
            food.append(entry)

        hotel_row = conn.execute(
            "SELECT * FROM hotel WHERE trip_id = ?", (trip_id,)
        ).fetchone()
        hotel = None
        if hotel_row:
            hotel = dict(hotel_row)
            hotel["no_receipt"] = bool(hotel["no_receipt"])

        return {**trip, "travel": travel, "food": food, "hotel": hotel}


def delete_trip(trip_id: int, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))


def get_trips_for_period(start: str, end: str, db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id FROM trips WHERE start_date >= ? AND start_date <= ? ORDER BY start_date ASC",
            (start, end)
        ).fetchall()
    return [get_trip_detail(row["id"], db_path) for row in rows]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_db.py -v
```

Expected: 8 tests pass.

---

### Task 5: App Shell

**Files:**
- Create: `main.py`
- Create: `ui/main_window.py`

**Interfaces:**
- Consumes: `constants.DATA_DIR`, `constants.RECEIPTS_DIR`, `db.init_db`
- Produces: running QApplication window with three placeholder tabs

- [ ] **Step 1: Write ui/main_window.py**

```python
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QLabel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tabs.addTab(QLabel("New Entry — coming soon"), "New Entry")
        self.tabs.addTab(QLabel("History — coming soon"), "History")
        self.tabs.addTab(QLabel("Reports — coming soon"), "Reports")
```

- [ ] **Step 2: Write main.py**

```python
import sys
from PyQt6.QtWidgets import QApplication
from constants import DATA_DIR, RECEIPTS_DIR
import db
from ui.main_window import MainWindow


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    db.init_db()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Launch the app and verify it opens**

```bash
python main.py
```

Expected: A window titled "Reimbursement Tracker" (~900×700) opens with three tabs: New Entry, History, Reports. Each tab shows its placeholder label. No errors in terminal.

---

### Task 6: Collapsible Section Widget

**Files:**
- Create: `ui/widgets/collapsible_section.py`

**Interfaces:**
- Produces: `CollapsibleSection(title: str)` widget
  - `content_layout() -> QVBoxLayout` — caller adds child widgets to this layout

- [ ] **Step 1: Write ui/widgets/collapsible_section.py**

```python
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QFrame


class CollapsibleSection(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._title = title

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._toggle_btn = QPushButton(f"▼  {title}")
        self._toggle_btn.setCheckable(True)
        self._toggle_btn.setChecked(True)
        self._toggle_btn.setStyleSheet(
            "QPushButton { text-align: left; padding: 6px 10px; font-weight: bold; "
            "background: #e8eaf0; border: none; border-radius: 4px; }"
            "QPushButton:hover { background: #d0d4e0; }"
        )
        self._toggle_btn.clicked.connect(self._on_toggle)

        self._content = QFrame()
        self._content.setFrameShape(QFrame.Shape.StyledPanel)
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(10, 8, 10, 8)

        layout.addWidget(self._toggle_btn)
        layout.addWidget(self._content)

    def _on_toggle(self, checked: bool):
        arrow = "▼" if checked else "▶"
        self._toggle_btn.setText(f"{arrow}  {self._title}")
        self._content.setVisible(checked)

    def content_layout(self) -> QVBoxLayout:
        return self._content_layout
```

- [ ] **Step 2: Manual verification**

In `ui/main_window.py`, temporarily replace one placeholder tab label with a CollapsibleSection to confirm it renders and collapses. Run `python main.py`, click the section header, verify it hides/shows. Revert the change after confirming — the real tabs replace the placeholders in later tasks.

---

### Task 7: Travel Section Widget

**Files:**
- Create: `ui/widgets/travel_section.py`

**Interfaces:**
- Consumes: `constants.DEFAULT_ROUTES`, `constants.MILEAGE_RATE`, `travel_calc.calculate_travel`
- Produces: `TravelSection` widget
  - `get_data() -> dict | None` — returns `None` if Driving not checked; otherwise `{mode, legs, roundtrip, total_miles, rate, total_amt}`
  - Signal: `changed` — emitted whenever any value changes

- [ ] **Step 1: Write ui/widgets/travel_section.py**

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QComboBox,
    QLabel, QLineEdit, QDoubleSpinBox, QRadioButton, QButtonGroup, QPushButton,
)
from PyQt6.QtCore import pyqtSignal
from constants import DEFAULT_ROUTES, MILEAGE_RATE
from travel_calc import calculate_travel


class _LegRow(QWidget):
    changed = pyqtSignal()
    remove_requested = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.from_field = QLineEdit()
        self.from_field.setPlaceholderText("From")
        self.to_field = QLineEdit()
        self.to_field.setPlaceholderText("To")
        self.miles_spin = QDoubleSpinBox()
        self.miles_spin.setRange(0, 9999)
        self.miles_spin.setDecimals(1)

        remove_btn = QPushButton("✕")
        remove_btn.setFixedWidth(30)
        remove_btn.clicked.connect(lambda: self.remove_requested.emit(self))

        for w in (QLabel("From:"), self.from_field,
                  QLabel("To:"), self.to_field,
                  QLabel("Miles:"), self.miles_spin,
                  remove_btn):
            layout.addWidget(w)

        self.from_field.textChanged.connect(self.changed)
        self.to_field.textChanged.connect(self.changed)
        self.miles_spin.valueChanged.connect(self.changed)

    def get_leg(self) -> dict:
        return {
            "from_city": self.from_field.text().strip(),
            "to_city": self.to_field.text().strip(),
            "miles": self.miles_spin.value(),
        }


class TravelSection(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._leg_rows: list[_LegRow] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Mode checkboxes
        self.driving_cb = QCheckBox("Driving")
        self.driving_cb.toggled.connect(self._on_driving_toggled)
        layout.addWidget(self.driving_cb)

        flight_cb = QCheckBox("Flight (coming soon)")
        flight_cb.setEnabled(False)
        bus_cb = QCheckBox("Bus (coming soon)")
        bus_cb.setEnabled(False)
        layout.addWidget(flight_cb)
        layout.addWidget(bus_cb)

        # Driving form (hidden until Driving checked)
        self._driving_form = QWidget()
        form = QVBoxLayout(self._driving_form)

        # Route dropdown
        route_row = QHBoxLayout()
        route_row.addWidget(QLabel("Route:"))
        self.route_combo = QComboBox()
        for r in DEFAULT_ROUTES:
            self.route_combo.addItem(r["label"], r)
        self.route_combo.addItem("Custom", None)
        self.route_combo.currentIndexChanged.connect(self._on_route_changed)
        route_row.addWidget(self.route_combo)
        route_row.addStretch()
        form.addLayout(route_row)

        # Custom single-route fields
        self._custom_widget = QWidget()
        custom_row = QHBoxLayout(self._custom_widget)
        custom_row.setContentsMargins(0, 0, 0, 0)
        self.custom_from = QLineEdit()
        self.custom_from.setPlaceholderText("From")
        self.custom_to = QLineEdit()
        self.custom_to.setPlaceholderText("To")
        self.custom_miles = QDoubleSpinBox()
        self.custom_miles.setRange(0, 9999)
        self.custom_miles.setDecimals(1)
        for w in (QLabel("From:"), self.custom_from,
                  QLabel("To:"), self.custom_to,
                  QLabel("Miles:"), self.custom_miles):
            custom_row.addWidget(w)
        self._custom_widget.setVisible(False)
        self.custom_from.textChanged.connect(self._recalculate)
        self.custom_to.textChanged.connect(self._recalculate)
        self.custom_miles.valueChanged.connect(self._recalculate)
        form.addWidget(self._custom_widget)

        # Trip type
        trip_row = QHBoxLayout()
        self._trip_group = QButtonGroup(self)
        self.roundtrip_radio = QRadioButton("Roundtrip")
        self.roundtrip_radio.setChecked(True)
        self.multicity_radio = QRadioButton("Multi-city")
        self._trip_group.addButton(self.roundtrip_radio)
        self._trip_group.addButton(self.multicity_radio)
        trip_row.addWidget(self.roundtrip_radio)
        trip_row.addWidget(self.multicity_radio)
        trip_row.addStretch()
        form.addLayout(trip_row)
        self.roundtrip_radio.toggled.connect(self._on_trip_type_changed)

        # Multi-city legs
        self._multicity_widget = QWidget()
        self._legs_layout = QVBoxLayout(self._multicity_widget)
        self._legs_layout.setContentsMargins(0, 0, 0, 0)
        add_btn = QPushButton("+ Add Leg")
        add_btn.clicked.connect(self._add_leg)
        self._legs_layout.addWidget(add_btn)
        self._multicity_widget.setVisible(False)
        form.addWidget(self._multicity_widget)

        # Calculated total
        self._total_label = QLabel("Total: 0.0 miles = $0.00")
        form.addWidget(self._total_label)

        self._driving_form.setVisible(False)
        layout.addWidget(self._driving_form)

    def _on_driving_toggled(self, checked: bool):
        self._driving_form.setVisible(checked)
        self._recalculate()
        self.changed.emit()

    def _on_route_changed(self, _index: int = 0):
        is_custom = self.route_combo.currentData() is None
        self._custom_widget.setVisible(is_custom)
        self._recalculate()

    def _on_trip_type_changed(self, is_roundtrip: bool):
        self._multicity_widget.setVisible(not is_roundtrip)
        self._recalculate()

    def _add_leg(self):
        leg = _LegRow()
        leg.changed.connect(self._recalculate)
        leg.remove_requested.connect(self._remove_leg)
        self._legs_layout.insertWidget(self._legs_layout.count() - 1, leg)
        self._leg_rows.append(leg)
        self._recalculate()

    def _remove_leg(self, leg: "_LegRow"):
        self._legs_layout.removeWidget(leg)
        leg.deleteLater()
        self._leg_rows.remove(leg)
        self._recalculate()

    def _build_legs(self) -> list[dict]:
        if not self.driving_cb.isChecked():
            return []
        if self.multicity_radio.isChecked():
            return [row.get_leg() for row in self._leg_rows]
        route = self.route_combo.currentData()
        if route is not None:
            return [{"from_city": route["from_city"], "to_city": route["to_city"], "miles": route["miles"]}]
        return [{"from_city": self.custom_from.text().strip(),
                 "to_city": self.custom_to.text().strip(),
                 "miles": self.custom_miles.value()}]

    def _recalculate(self):
        legs = self._build_legs()
        result = calculate_travel(legs, self.roundtrip_radio.isChecked())
        self._total_label.setText(
            f"Total: {result['total_miles']:.1f} miles = ${result['total_amt']:.2f}"
        )
        self.changed.emit()

    def get_data(self) -> dict | None:
        if not self.driving_cb.isChecked():
            return None
        legs = self._build_legs()
        roundtrip = self.roundtrip_radio.isChecked()
        calc = calculate_travel(legs, roundtrip)
        return {
            "mode": "driving",
            "legs": legs,
            "roundtrip": roundtrip,
            "total_miles": calc["total_miles"],
            "rate": MILEAGE_RATE,
            "total_amt": calc["total_amt"],
        }
```

- [ ] **Step 2: Manual verification**

Temporarily drop a `TravelSection` into the New Entry placeholder tab in `ui/main_window.py`, run `python main.py`, and verify:
- Driving checkbox shows/hides the form
- Dallas→Houston defaults show 251 mi, roundtrip shows $351.40
- Custom option shows text fields
- Multi-city lets you add/remove legs and recalculates

Revert the temporary change after confirming.

---

### Task 8: Food Section Widget

**Files:**
- Create: `ui/widgets/food_section.py`

**Interfaces:**
- Consumes: `constants.MEAL_RATES`, `food_calc.calculate_food_day`
- Produces: `FoodSection` widget
  - `set_date_range(start: date, end: date)` — regenerates per-day rows
  - `get_data() -> list[dict]` — list of `{entry_date, breakfast, lunch, dinner, incidentals, day_total}`

- [ ] **Step 1: Write ui/widgets/food_section.py**

```python
from datetime import date, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QLabel, QScrollArea,
)
from PyQt6.QtCore import pyqtSignal
from constants import MEAL_RATES
from food_calc import calculate_food_day


class _FoodDayRow(QWidget):
    changed = pyqtSignal()

    def __init__(self, entry_date: date, parent=None):
        super().__init__(parent)
        self.entry_date = entry_date
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)

        layout.addWidget(QLabel(entry_date.strftime("%a %b %d")))

        self.breakfast_cb  = QCheckBox(f"Breakfast (${MEAL_RATES['breakfast']:.0f})")
        self.lunch_cb      = QCheckBox(f"Lunch (${MEAL_RATES['lunch']:.0f})")
        self.dinner_cb     = QCheckBox(f"Dinner (${MEAL_RATES['dinner']:.0f})")
        self.incidentals_cb = QCheckBox(f"Incidentals (${MEAL_RATES['incidentals']:.0f})")

        for cb in (self.breakfast_cb, self.lunch_cb, self.dinner_cb, self.incidentals_cb):
            cb.setChecked(True)
            cb.toggled.connect(self.changed)
            layout.addWidget(cb)

        layout.addStretch()

    def get_data(self) -> dict:
        return {
            "entry_date": self.entry_date.isoformat(),
            "breakfast":   self.breakfast_cb.isChecked(),
            "lunch":       self.lunch_cb.isChecked(),
            "dinner":      self.dinner_cb.isChecked(),
            "incidentals": self.incidentals_cb.isChecked(),
            "day_total": calculate_food_day(
                self.breakfast_cb.isChecked(),
                self.lunch_cb.isChecked(),
                self.dinner_cb.isChecked(),
                self.incidentals_cb.isChecked(),
            ),
        }


class FoodSection(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._day_rows: list[_FoodDayRow] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(2)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._rows_container)
        scroll.setMaximumHeight(260)
        layout.addWidget(scroll)

        self._subtotal_label = QLabel("Food subtotal: $0.00")
        layout.addWidget(self._subtotal_label)

    def set_date_range(self, start: date | None, end: date | None):
        for row in self._day_rows:
            self._rows_layout.removeWidget(row)
            row.deleteLater()
        self._day_rows.clear()

        if not start or not end or start > end:
            self._subtotal_label.setText("Food subtotal: $0.00")
            return

        current = start
        while current <= end:
            row = _FoodDayRow(current)
            row.changed.connect(self._recalculate)
            self._rows_layout.addWidget(row)
            self._day_rows.append(row)
            current += timedelta(days=1)

        self._recalculate()

    def _recalculate(self):
        total = sum(row.get_data()["day_total"] for row in self._day_rows)
        self._subtotal_label.setText(f"Food subtotal: ${total:.2f}")
        self.changed.emit()

    def get_data(self) -> list[dict]:
        return [row.get_data() for row in self._day_rows]
```

- [ ] **Step 2: Manual verification**

Temporarily drop a `FoodSection` into the New Entry tab with `set_date_range(date(2026,6,1), date(2026,6,3))`, run `python main.py`. Verify: 3 rows appear with all 4 checkboxes pre-checked; unchecking updates the subtotal. Revert after confirming.

---

### Task 9: Hotel Section Widget

**Files:**
- Create: `ui/widgets/hotel_section.py`

**Interfaces:**
- Produces: `HotelSection` widget
  - `validate() -> str | None` — returns error message or None
  - `get_data() -> dict` — `{hotel_name: str|None, total_cost: float, receipt_path: Path|None, no_receipt: bool}`
  - `reset()` — clears all fields

- [ ] **Step 1: Write ui/widgets/hotel_section.py**

```python
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QDoubleSpinBox, QCheckBox, QPushButton, QFileDialog,
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import pyqtSignal, Qt


class HotelSection(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._receipt_path: Path | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Hotel name (optional)
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Hotel Name (optional):"))
        self.name_field = QLineEdit()
        name_row.addWidget(self.name_field)
        layout.addLayout(name_row)

        # Total cost
        cost_row = QHBoxLayout()
        cost_row.addWidget(QLabel("Total Cost ($):"))
        self.cost_spin = QDoubleSpinBox()
        self.cost_spin.setRange(0, 99999)
        self.cost_spin.setDecimals(2)
        self.cost_spin.valueChanged.connect(self.changed)
        cost_row.addWidget(self.cost_spin)
        cost_row.addStretch()
        layout.addLayout(cost_row)

        # Receipt row
        receipt_row = QHBoxLayout()
        self.receipt_btn = QPushButton("Attach Receipt")
        self.receipt_btn.clicked.connect(self._pick_receipt)
        self.no_receipt_cb = QCheckBox("No receipt available")
        self.no_receipt_cb.toggled.connect(self._on_no_receipt_toggled)
        receipt_row.addWidget(self.receipt_btn)
        receipt_row.addWidget(self.no_receipt_cb)
        receipt_row.addStretch()
        layout.addLayout(receipt_row)

        # Thumbnail
        self._thumbnail = QLabel()
        self._thumbnail.setFixedSize(120, 80)
        self._thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._thumbnail.setStyleSheet("border: 1px solid #ccc; background: #f5f5f5;")
        self._thumbnail.setVisible(False)
        layout.addWidget(self._thumbnail)

        self._receipt_label = QLabel("No receipt attached")
        self._receipt_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(self._receipt_label)

    def _pick_receipt(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Receipt", "", "Images (*.png *.jpg *.jpeg *.pdf)"
        )
        if not path:
            return
        self._receipt_path = Path(path)
        self._receipt_label.setText(self._receipt_path.name)
        pixmap = QPixmap(str(self._receipt_path))
        if not pixmap.isNull():
            self._thumbnail.setPixmap(
                pixmap.scaled(120, 80,
                              Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
            )
            self._thumbnail.setVisible(True)
        self.changed.emit()

    def _on_no_receipt_toggled(self, checked: bool):
        self.receipt_btn.setEnabled(not checked)
        if checked:
            self._receipt_path = None
            self._thumbnail.setVisible(False)
            self._receipt_label.setText("Receipt waived")
        else:
            self._receipt_label.setText("No receipt attached")
        self.changed.emit()

    def validate(self) -> str | None:
        if self.cost_spin.value() == 0.0:
            return "Hotel total cost is required."
        if not self._receipt_path and not self.no_receipt_cb.isChecked():
            return "Please attach a receipt or check 'No receipt available'."
        return None

    def get_data(self) -> dict:
        return {
            "hotel_name":   self.name_field.text().strip() or None,
            "total_cost":   self.cost_spin.value(),
            "receipt_path": self._receipt_path,
            "no_receipt":   self.no_receipt_cb.isChecked(),
        }

    def reset(self):
        self.name_field.clear()
        self.cost_spin.setValue(0.0)
        self.no_receipt_cb.setChecked(False)
        self._receipt_path = None
        self._thumbnail.setVisible(False)
        self._receipt_label.setText("No receipt attached")
        self.receipt_btn.setEnabled(True)
```

- [ ] **Step 2: Manual verification**

Drop a `HotelSection` into the New Entry tab temporarily, run `python main.py`. Verify: cost field accepts values, receipt picker opens file browser, no-receipt checkbox disables the attach button and updates the label. Revert after confirming.

---

### Task 10: New Entry Tab

**Files:**
- Modify: `ui/main_window.py` (replace placeholder with real tab)
- Create: `ui/tab_new_entry.py`

**Interfaces:**
- Consumes: `CollapsibleSection`, `TravelSection`, `FoodSection`, `HotelSection`, `db.*`, `constants.RECEIPTS_DIR`
- Produces: `TabNewEntry` widget
  - Signal: `trip_saved` — emitted after successful DB write

- [ ] **Step 1: Write ui/tab_new_entry.py**

```python
import shutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QDateEdit, QScrollArea,
)
from PyQt6.QtCore import QDate, pyqtSignal
import db
from constants import RECEIPTS_DIR
from ui.widgets.collapsible_section import CollapsibleSection
from ui.widgets.travel_section import TravelSection
from ui.widgets.food_section import FoodSection
from ui.widgets.hotel_section import HotelSection


class TabNewEntry(QWidget):
    trip_saved = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setSpacing(12)

        # Date range
        date_row = QHBoxLayout()
        date_row.addWidget(QLabel("Start Date:"))
        self.start_date = QDateEdit(QDate.currentDate())
        self.start_date.setCalendarPopup(True)
        date_row.addWidget(self.start_date)
        date_row.addWidget(QLabel("End Date:"))
        self.end_date = QDateEdit(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        date_row.addWidget(self.end_date)
        date_row.addStretch()
        layout.addLayout(date_row)

        self.start_date.dateChanged.connect(self._on_dates_changed)
        self.end_date.dateChanged.connect(self._on_dates_changed)

        # Travel
        travel_sec = CollapsibleSection("Travel")
        self.travel_widget = TravelSection()
        travel_sec.content_layout().addWidget(self.travel_widget)
        layout.addWidget(travel_sec)

        # Food
        food_sec = CollapsibleSection("Food")
        self.food_widget = FoodSection()
        food_sec.content_layout().addWidget(self.food_widget)
        layout.addWidget(food_sec)

        # Hotel
        hotel_sec = CollapsibleSection("Hotel")
        self.hotel_widget = HotelSection()
        hotel_sec.content_layout().addWidget(self.hotel_widget)
        layout.addWidget(hotel_sec)

        # Inline error label
        self._error_label = QLabel()
        self._error_label.setStyleSheet("color: red;")
        self._error_label.setVisible(False)
        layout.addWidget(self._error_label)

        submit_btn = QPushButton("Submit Expense Report")
        submit_btn.setFixedHeight(40)
        submit_btn.clicked.connect(self._submit)
        layout.addWidget(submit_btn)

        layout.addStretch()
        self._on_dates_changed()

    def _on_dates_changed(self):
        start = self.start_date.date().toPyDate()
        end = self.end_date.date().toPyDate()
        self.food_widget.set_date_range(start, end)

    def _submit(self):
        self._error_label.setVisible(False)

        hotel_error = self.hotel_widget.validate()
        if hotel_error:
            self._error_label.setText(hotel_error)
            self._error_label.setVisible(True)
            return

        start = self.start_date.date().toString("yyyy-MM-dd")
        end = self.end_date.date().toString("yyyy-MM-dd")
        trip_id = db.save_trip(start, end)

        travel = self.travel_widget.get_data()
        if travel:
            db.save_travel(
                trip_id, travel["mode"], travel["legs"],
                travel["roundtrip"], travel["total_miles"],
                travel["rate"], travel["total_amt"]
            )

        for entry in self.food_widget.get_data():
            db.save_food_entry(
                trip_id, entry["entry_date"],
                entry["breakfast"], entry["lunch"],
                entry["dinner"], entry["incidentals"],
                entry["day_total"]
            )

        hotel = self.hotel_widget.get_data()
        receipt_filename = None
        if hotel["receipt_path"]:
            RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
            dest = RECEIPTS_DIR / f"receipt_{trip_id}{hotel['receipt_path'].suffix}"
            shutil.copy2(hotel["receipt_path"], dest)
            receipt_filename = dest.name

        db.save_hotel(
            trip_id, hotel["hotel_name"], hotel["total_cost"],
            receipt_filename, hotel["no_receipt"]
        )

        self._reset_form()
        self.trip_saved.emit()

    def _reset_form(self):
        today = QDate.currentDate()
        self.start_date.setDate(today)
        self.end_date.setDate(today)
        self.travel_widget.driving_cb.setChecked(False)
        self.hotel_widget.reset()
        self._on_dates_changed()
```

- [ ] **Step 2: Wire tab into main_window.py**

Replace the entire content of `ui/main_window.py`:

```python
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QLabel
from ui.tab_new_entry import TabNewEntry


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new = TabNewEntry()
        self.tabs.addTab(self.tab_new, "New Entry")
        self.tabs.addTab(QLabel("History — coming soon"), "History")
        self.tabs.addTab(QLabel("Reports — coming soon"), "Reports")
```

- [ ] **Step 3: Manual verification**

Run `python main.py`. Test the full New Entry flow:
1. Set a date range spanning 2 days — verify two food rows appear with all boxes checked
2. Check Driving, select Dallas→Houston, Roundtrip — verify total shows 502 miles = $351.40
3. Enter a hotel cost, check "No receipt available"
4. Click Submit — verify no error, form resets, terminal shows no exceptions

---

### Task 11: History Tab

**Files:**
- Create: `ui/tab_history.py`
- Modify: `ui/main_window.py` (replace History placeholder, wire `trip_saved` signal)

**Interfaces:**
- Consumes: `db.get_all_trips`, `db.get_trip_detail`, `db.delete_trip`
- Produces: `TabHistory` widget
  - `refresh()` — reloads all trips from DB

- [ ] **Step 1: Write ui/tab_history.py**

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QMessageBox, QHeaderView,
)
from PyQt6.QtCore import Qt
import db


class TabHistory(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(
            ["Date Range", "Travel $", "Food $", "Hotel $", "Grand Total"]
        )
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            self.tree.header().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        self.tree.setAlternatingRowColors(True)
        layout.addWidget(self.tree)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.delete_btn = QPushButton("Delete Selected Trip")
        self.delete_btn.setEnabled(False)
        self.delete_btn.clicked.connect(self._delete_selected)
        btn_row.addWidget(self.delete_btn)
        layout.addLayout(btn_row)

        self.tree.itemSelectionChanged.connect(self._on_selection_changed)

    def refresh(self):
        self.tree.clear()
        self.delete_btn.setEnabled(False)

        for trip in db.get_all_trips():
            item = QTreeWidgetItem([
                f"{trip['start_date']} – {trip['end_date']}",
                f"${trip['travel_total']:.2f}",
                f"${trip['food_total']:.2f}",
                f"${trip['hotel_total']:.2f}",
                f"${trip['grand_total']:.2f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, trip["id"])

            detail = db.get_trip_detail(trip["id"])

            if detail.get("travel"):
                t = detail["travel"]
                legs_str = " + ".join(
                    f"{l['from_city']}→{l['to_city']} ({l['miles']}mi)"
                    for l in t["legs"]
                )
                rt = " (roundtrip)" if t["roundtrip"] else ""
                child = QTreeWidgetItem([
                    "", f"Driving{rt}: {legs_str} — "
                        f"{t['total_miles']:.1f}mi × ${t['rate']:.2f} = ${t['total_amt']:.2f}",
                    "", "", "",
                ])
                item.addChild(child)

            for food in detail.get("food", []):
                meals = [
                    name for name, checked in [
                        ("Breakfast", food["breakfast"]),
                        ("Lunch", food["lunch"]),
                        ("Dinner", food["dinner"]),
                        ("Incidentals", food["incidentals"]),
                    ] if checked
                ]
                child = QTreeWidgetItem([
                    "", "",
                    f"{food['entry_date']}: {', '.join(meals)} = ${food['day_total']:.2f}",
                    "", "",
                ])
                item.addChild(child)

            if detail.get("hotel"):
                h = detail["hotel"]
                name = h["hotel_name"] or "Hotel"
                receipt = (h["receipt_file"] or ("waived" if h["no_receipt"] else "missing"))
                child = QTreeWidgetItem([
                    "", "", "",
                    f"{name} — ${h['total_cost']:.2f} (receipt: {receipt})",
                    "",
                ])
                item.addChild(child)

            self.tree.addTopLevelItem(item)

    def _on_selection_changed(self):
        selected = self.tree.selectedItems()
        is_top = bool(selected) and selected[0].parent() is None
        self.delete_btn.setEnabled(is_top)

    def _delete_selected(self):
        selected = self.tree.selectedItems()
        if not selected or selected[0].parent() is not None:
            return
        item = selected[0]
        trip_id = item.data(0, Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(
            self, "Delete Trip",
            f"Delete trip {item.text(0)}? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            db.delete_trip(trip_id)
            self.refresh()
```

- [ ] **Step 2: Update ui/main_window.py to wire all three tabs**

Replace the entire content of `ui/main_window.py`:

```python
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QLabel
from ui.tab_new_entry import TabNewEntry
from ui.tab_history import TabHistory


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new = TabNewEntry()
        self.tab_history = TabHistory()

        self.tabs.addTab(self.tab_new, "New Entry")
        self.tabs.addTab(self.tab_history, "History")
        self.tabs.addTab(QLabel("Reports — coming soon"), "Reports")

        self.tab_new.trip_saved.connect(self.tab_history.refresh)
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _on_tab_changed(self, index: int):
        if self.tabs.widget(index) is self.tab_history:
            self.tab_history.refresh()
```

- [ ] **Step 3: Manual verification**

Run `python main.py`. Submit a trip via New Entry, switch to History. Verify: the trip appears as a row sorted by date, clicking it expands sub-rows showing travel/food/hotel detail, Delete button is enabled when a trip row is selected, confirmation dialog appears before deletion.

---

### Task 12: XLSX Exporter

**Files:**
- Create: `export/xlsx_exporter.py`
- Create: `tests/test_xlsx_exporter.py`

**Interfaces:**
- Consumes: `constants.MEAL_RATES`
- Produces: `generate_report(trips: list[dict], output_path: Path)`
  - `trips` is a list of full trip detail dicts (same shape as `db.get_trip_detail` return value)

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_xlsx_exporter.py
import pytest
from pathlib import Path
from export.xlsx_exporter import generate_report
from openpyxl import load_workbook

SAMPLE_TRIPS = [
    {
        "id": 1,
        "start_date": "2026-06-01",
        "end_date": "2026-06-02",
        "travel": {
            "mode": "driving",
            "legs": [{"from_city": "Dallas, TX", "to_city": "Houston, TX", "miles": 251}],
            "roundtrip": True,
            "total_miles": 502.0,
            "rate": 0.70,
            "total_amt": 351.40,
        },
        "food": [
            {"entry_date": "2026-06-01", "breakfast": True, "lunch": True,
             "dinner": True, "incidentals": True, "day_total": 80.0},
            {"entry_date": "2026-06-02", "breakfast": True, "lunch": False,
             "dinner": True, "incidentals": True, "day_total": 58.0},
        ],
        "hotel": {
            "hotel_name": "Marriott Houston",
            "total_cost": 189.00,
            "receipt_file": "receipt_1.jpg",
            "no_receipt": False,
        },
    }
]


def test_generates_four_sheets(tmp_path):
    out = tmp_path / "report.xlsx"
    generate_report(SAMPLE_TRIPS, out)
    wb = load_workbook(str(out))
    assert wb.sheetnames == ["Summary", "Travel", "Food", "Hotel"]


def test_summary_headers(tmp_path):
    out = tmp_path / "report.xlsx"
    generate_report(SAMPLE_TRIPS, out)
    ws = load_workbook(str(out))["Summary"]
    headers = [cell.value for cell in ws[1]]
    assert headers == ["Date Range", "Travel $", "Food $", "Hotel $", "Grand Total $"]


def test_summary_totals_row(tmp_path):
    out = tmp_path / "report.xlsx"
    generate_report(SAMPLE_TRIPS, out)
    ws = load_workbook(str(out))["Summary"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[-1][0] == "TOTAL"
    assert rows[-1][1] == pytest.approx(351.40)
    assert rows[-1][2] == pytest.approx(138.0)
    assert rows[-1][3] == pytest.approx(189.00)
    assert rows[-1][4] == pytest.approx(678.40)


def test_food_sheet_rows(tmp_path):
    out = tmp_path / "report.xlsx"
    generate_report(SAMPLE_TRIPS, out)
    ws = load_workbook(str(out))["Food"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[1][0] == "2026-06-01"
    assert rows[1][-1] == 80.0
    assert rows[2][0] == "2026-06-02"
    assert rows[2][-1] == 58.0


def test_hotel_sheet_name(tmp_path):
    out = tmp_path / "report.xlsx"
    generate_report(SAMPLE_TRIPS, out)
    ws = load_workbook(str(out))["Hotel"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[1][1] == "Marriott Houston"
    assert rows[1][2] == pytest.approx(189.00)


def test_no_travel_trip(tmp_path):
    trips = [{
        "id": 2, "start_date": "2026-06-05", "end_date": "2026-06-05",
        "travel": None,
        "food": [{"entry_date": "2026-06-05", "breakfast": True, "lunch": True,
                  "dinner": True, "incidentals": True, "day_total": 80.0}],
        "hotel": None,
    }]
    out = tmp_path / "report2.xlsx"
    generate_report(trips, out)
    ws = load_workbook(str(out))["Summary"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[1][1] == 0   # travel
    assert rows[1][2] == 80.0
    assert rows[1][3] == 0   # hotel
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_xlsx_exporter.py -v
```

Expected: `ModuleNotFoundError: No module named 'export.xlsx_exporter'`

- [ ] **Step 3: Write export/xlsx_exporter.py**

```python
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from constants import MEAL_RATES


def generate_report(trips: list[dict], output_path: Path):
    wb = Workbook()
    wb.active.title = "Summary"
    _write_summary(wb.active, trips)
    _write_travel(wb.create_sheet("Travel"), trips)
    _write_food(wb.create_sheet("Food"), trips)
    _write_hotel(wb.create_sheet("Hotel"), trips)
    wb.save(str(output_path))


def _header(ws, cols: list[str]):
    ws.append(cols)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="D9E1F2")


def _write_summary(ws, trips: list[dict]):
    _header(ws, ["Date Range", "Travel $", "Food $", "Hotel $", "Grand Total $"])
    t_sum = f_sum = h_sum = g_sum = 0.0
    for trip in trips:
        t = round(trip["travel"]["total_amt"], 2) if trip.get("travel") else 0
        f = round(sum(e["day_total"] for e in trip.get("food", [])), 2)
        h = round(trip["hotel"]["total_cost"], 2) if trip.get("hotel") else 0
        g = round(t + f + h, 2)
        ws.append([f"{trip['start_date']} – {trip['end_date']}", t, f, h, g])
        t_sum += t; f_sum += f; h_sum += h; g_sum += g
    ws.append(["TOTAL", round(t_sum, 2), round(f_sum, 2), round(h_sum, 2), round(g_sum, 2)])
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)


def _write_travel(ws, trips: list[dict]):
    _header(ws, ["Date Range", "Route", "Miles", "Rate", "Amount $"])
    for trip in trips:
        if not trip.get("travel"):
            continue
        t = trip["travel"]
        legs = " + ".join(
            f"{l['from_city']}→{l['to_city']}" for l in t["legs"]
        )
        rt = " (roundtrip)" if t["roundtrip"] else ""
        ws.append([
            f"{trip['start_date']} – {trip['end_date']}",
            f"{legs}{rt}", t["total_miles"], t["rate"], t["total_amt"],
        ])


def _write_food(ws, trips: list[dict]):
    _header(ws, ["Date", "Breakfast $", "Lunch $", "Dinner $", "Incidentals $", "Day Total $"])
    for trip in trips:
        for entry in trip.get("food", []):
            ws.append([
                entry["entry_date"],
                MEAL_RATES["breakfast"] if entry["breakfast"] else 0,
                MEAL_RATES["lunch"]     if entry["lunch"]     else 0,
                MEAL_RATES["dinner"]    if entry["dinner"]    else 0,
                MEAL_RATES["incidentals"] if entry["incidentals"] else 0,
                entry["day_total"],
            ])


def _write_hotel(ws, trips: list[dict]):
    _header(ws, ["Date Range", "Hotel Name", "Total Cost $", "Receipt File"])
    for trip in trips:
        if not trip.get("hotel"):
            continue
        h = trip["hotel"]
        receipt = h["receipt_file"] or ("waived" if h["no_receipt"] else "missing")
        ws.append([
            f"{trip['start_date']} – {trip['end_date']}",
            h["hotel_name"] or "",
            h["total_cost"],
            receipt,
        ])
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_xlsx_exporter.py -v
```

Expected: 6 tests pass.

---

### Task 13: Reports Tab

**Files:**
- Create: `ui/tab_reports.py`
- Modify: `ui/main_window.py` (replace Reports placeholder)

**Interfaces:**
- Consumes: `db.get_trips_for_period`, `export.xlsx_exporter.generate_report`
- Produces: `TabReports` widget

- [ ] **Step 1: Write ui/tab_reports.py**

```python
import calendar
from datetime import date
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QSpinBox, QPushButton, QMessageBox, QButtonGroup, QRadioButton,
)
import db
from export.xlsx_exporter import generate_report


class TabReports(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Period toggle
        toggle_row = QHBoxLayout()
        self._period_group = QButtonGroup(self)
        self.month_radio = QRadioButton("Month")
        self.month_radio.setChecked(True)
        self.year_radio = QRadioButton("Year")
        self._period_group.addButton(self.month_radio)
        self._period_group.addButton(self.year_radio)
        toggle_row.addWidget(QLabel("Report Period:"))
        toggle_row.addWidget(self.month_radio)
        toggle_row.addWidget(self.year_radio)
        toggle_row.addStretch()
        layout.addLayout(toggle_row)

        # Month picker
        self._month_widget = QWidget()
        month_row = QHBoxLayout(self._month_widget)
        month_row.setContentsMargins(0, 0, 0, 0)
        self.month_combo = QComboBox()
        for m in ["January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November", "December"]:
            self.month_combo.addItem(m)
        self.month_combo.setCurrentIndex(date.today().month - 1)
        self.month_year_spin = QSpinBox()
        self.month_year_spin.setRange(2020, 2100)
        self.month_year_spin.setValue(date.today().year)
        month_row.addWidget(self.month_combo)
        month_row.addWidget(self.month_year_spin)
        month_row.addStretch()
        layout.addWidget(self._month_widget)

        # Year picker
        self._year_widget = QWidget()
        year_row = QHBoxLayout(self._year_widget)
        year_row.setContentsMargins(0, 0, 0, 0)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2020, 2100)
        self.year_spin.setValue(date.today().year)
        year_row.addWidget(self.year_spin)
        year_row.addStretch()
        self._year_widget.setVisible(False)
        layout.addWidget(self._year_widget)

        self.month_radio.toggled.connect(self._on_period_toggled)

        gen_btn = QPushButton("Generate Report")
        gen_btn.setFixedHeight(36)
        gen_btn.clicked.connect(self._generate)
        layout.addWidget(gen_btn)

        layout.addStretch()

    def _on_period_toggled(self, month_selected: bool):
        self._month_widget.setVisible(month_selected)
        self._year_widget.setVisible(not month_selected)

    def _generate(self):
        if self.month_radio.isChecked():
            month = self.month_combo.currentIndex() + 1
            year = self.month_year_spin.value()
            _, last_day = calendar.monthrange(year, month)
            start = f"{year:04d}-{month:02d}-01"
            end   = f"{year:04d}-{month:02d}-{last_day:02d}"
            filename = f"Reimbursements_{self.month_combo.currentText()}_{year}.xlsx"
        else:
            year = self.year_spin.value()
            start = f"{year:04d}-01-01"
            end   = f"{year:04d}-12-31"
            filename = f"Reimbursements_{year}.xlsx"

        trips = db.get_trips_for_period(start, end)
        if not trips:
            QMessageBox.information(
                self, "No Data", "No trips found for the selected period."
            )
            return

        output = Path.home() / "Desktop" / filename
        generate_report(trips, output)
        QMessageBox.information(self, "Report Generated", f"Saved to:\n{output}")
```

- [ ] **Step 2: Update ui/main_window.py with all three real tabs**

Replace the entire content of `ui/main_window.py`:

```python
from PyQt6.QtWidgets import QMainWindow, QTabWidget
from ui.tab_new_entry import TabNewEntry
from ui.tab_history import TabHistory
from ui.tab_reports import TabReports


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new     = TabNewEntry()
        self.tab_history = TabHistory()
        self.tab_reports = TabReports()

        self.tabs.addTab(self.tab_new,     "New Entry")
        self.tabs.addTab(self.tab_history, "History")
        self.tabs.addTab(self.tab_reports, "Reports")

        self.tab_new.trip_saved.connect(self.tab_history.refresh)
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _on_tab_changed(self, index: int):
        if self.tabs.widget(index) is self.tab_history:
            self.tab_history.refresh()
```

- [ ] **Step 3: Run full test suite**

```bash
pytest -v
```

Expected: all tests across test_constants, test_travel_calc, test_food_calc, test_db, test_xlsx_exporter pass.

- [ ] **Step 4: End-to-end manual verification**

Run `python main.py` and exercise the full workflow:

1. **New Entry:** Submit a 3-day trip (Dallas→Houston roundtrip, all meals, hotel with cost and no-receipt) — verify form resets and History refreshes automatically
2. **History:** Expand the new trip row, verify all detail is correct, test Delete (confirm then cancel; then confirm and delete)
3. **Reports:** Switch to month view for June 2026, click Generate Report — verify xlsx appears on Desktop, open it and confirm 4 sheets with correct data
4. **Year report:** Switch to Year view, generate — verify the file name is `Reimbursements_2026.xlsx`
5. **Empty period:** Select a month with no trips, click Generate — verify "No Data" dialog appears

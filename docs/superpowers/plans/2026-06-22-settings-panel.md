# Settings Panel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Settings tab that lets the user edit the five reimbursement rates (mileage, breakfast, lunch, dinner, incidentals), persisting them in SQLite and propagating changes immediately to the New Entry tab.

**Architecture:** Rates live in a new `settings` SQLite table (key/value). `TabSettings` reads and writes this table via two new `db.py` functions, then emits a `settings_changed` signal that `MainWindow` connects to `TabNewEntry.refresh_rates`, which pushes the new values into `TravelSection` and `FoodSection` via setter methods. Historical trip records are unaffected — `travel.rate` is stored per-trip and `food_entries.day_total` is baked in at save time.

**Tech Stack:** Python 3.11+, PyQt6 6.6+, SQLite (`sqlite3` stdlib), pytest 8+ / pytest-qt 4.4+

## Global Constraints

- Python 3.11+ syntax throughout
- `pathlib.Path` for all file paths — no hardcoded separators
- All money as `float` in SQLite (REAL columns)
- All rates read from `constants.py` as defaults — never hardcoded in UI or business logic
- `db.py` functions accept optional `db_path=None` for test injection
- Cross-platform: no Mac-specific APIs
- SQLite is the source of truth; tests use `tmp_db` fixture from `tests/conftest.py`

---

## File Map

| File | Change |
|---|---|
| `db.py` | Add `settings` table to `init_db`, add `get_settings`, `save_settings` |
| `food_calc.py` | Add optional `meal_rates` param to `calculate_food_day` and `calculate_food_total` |
| `ui/widgets/travel_section.py` | Add `self._rate` field, `set_mileage_rate`, pass `self._rate` to `calculate_travel` |
| `ui/widgets/food_section.py` | Add `self._meal_rates`/`_start`/`_end` fields, update `_FoodDayRow` to accept `meal_rates`, add `set_meal_rates` |
| `ui/tab_settings.py` | **Create** — form widget with 5 spinboxes, Save, Reset to Defaults |
| `ui/main_window.py` | Add 4th tab, load settings on startup, wire `settings_changed` signal |
| `ui/tab_new_entry.py` | Add `refresh_rates(mileage_rate, meal_rates)` method |
| `tests/test_db.py` | Add 3 tests for `get_settings` and `save_settings` |
| `tests/test_food_calc.py` | Add 1 test for `calculate_food_day` with custom `meal_rates` |
| `tests/test_tab_settings.py` | **Create** — 6 pytest-qt tests for `TabSettings` |

---

### Task 1: DB Settings Layer

**Files:**
- Modify: `db.py`
- Modify: `tests/test_db.py`

**Interfaces:**
- Produces:
  - `get_settings(db_path=None) -> dict[str, float]` — returns all 5 keys, falls back to `constants` defaults for any missing key
  - `save_settings(rates: dict[str, float], db_path=None) -> None` — upserts all 5 rate keys

- [ ] **Step 1: Write three failing tests in `tests/test_db.py`**

Add these imports at the top if not present:
```python
from db import (
    save_trip, save_travel, save_food_entry, save_hotel,
    get_all_trips, get_trip_detail, delete_trip, get_trips_for_period,
    get_settings, save_settings,
)
import constants
```

Add at the bottom of `tests/test_db.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_db.py::test_get_settings_returns_defaults_when_empty tests/test_db.py::test_save_and_get_settings tests/test_db.py::test_save_settings_overwrites_existing -v
```

Expected: ImportError or AttributeError — `get_settings` and `save_settings` don't exist yet.

- [ ] **Step 3: Add `settings` table to `init_db` in `db.py`**

In `init_db`, extend the `executescript` string — add this table after the `hotel` table block (before the closing `"""`):

```python
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value REAL NOT NULL
            );
```

- [ ] **Step 4: Add `get_settings` to `db.py`**

Add after `get_trips_for_period`:

```python
def get_settings(db_path=None) -> dict[str, float]:
    defaults = {
        "mileage_rate": constants.MILEAGE_RATE,
        "breakfast":    constants.MEAL_RATES["breakfast"],
        "lunch":        constants.MEAL_RATES["lunch"],
        "dinner":       constants.MEAL_RATES["dinner"],
        "incidentals":  constants.MEAL_RATES["incidentals"],
    }
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    stored = {row["key"]: row["value"] for row in rows}
    return {k: stored.get(k, defaults[k]) for k in defaults}
```

- [ ] **Step 5: Add `save_settings` to `db.py`**

Add after `get_settings`:

```python
def save_settings(rates: dict[str, float], db_path=None) -> None:
    with get_connection(db_path) as conn:
        for key, value in rates.items():
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
pytest tests/test_db.py -v
```

Expected: all pass (existing 9 + 3 new = 12 total).

- [ ] **Step 7: Commit**

```bash
git add db.py tests/test_db.py
git commit -m "feat(settings): add settings table with get_settings and save_settings"
```

---

### Task 2: Rate-Aware Calc and Widgets

**Files:**
- Modify: `food_calc.py`
- Modify: `tests/test_food_calc.py`
- Modify: `ui/widgets/travel_section.py`
- Modify: `ui/widgets/food_section.py`

**Interfaces:**
- Consumes: `get_settings` from Task 1 (signature above)
- Produces:
  - `calculate_food_day(breakfast, lunch, dinner, incidentals, meal_rates=None)` — same as before when `meal_rates` is None
  - `TravelSection.set_mileage_rate(rate: float) -> None`
  - `FoodSection.set_meal_rates(rates: dict) -> None`

- [ ] **Step 1: Add a failing test for `calculate_food_day` with custom rates**

In `tests/test_food_calc.py`, add:

```python
def test_custom_meal_rates():
    custom = {"breakfast": 25.0, "lunch": 30.0, "dinner": 40.0, "incidentals": 10.0}
    assert calculate_food_day(True, True, False, False, custom) == pytest.approx(55.0)
```

Add `import pytest` at the top of `tests/test_food_calc.py` if not present.

- [ ] **Step 2: Run to verify it fails**

```bash
pytest tests/test_food_calc.py::test_custom_meal_rates -v
```

Expected: FAIL — `calculate_food_day` does not accept a 5th argument.

- [ ] **Step 3: Update `food_calc.py` to accept optional `meal_rates`**

Replace the entire contents of `food_calc.py` with:

```python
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
```

- [ ] **Step 4: Run food_calc tests to verify all pass**

```bash
pytest tests/test_food_calc.py -v
```

Expected: all 8 pass.

- [ ] **Step 5: Update `ui/widgets/travel_section.py`**

Make three changes:

**a) In `__init__`, add `self._rate` after `self._leg_rows`:**

```python
def __init__(self, parent=None):
    super().__init__(parent)
    self._leg_rows: list[_LegRow] = []
    self._rate: float = constants.MILEAGE_RATE
    self._setup_ui()
```

Also add `import constants` at the top (it currently imports `DEFAULT_ROUTES, MILEAGE_RATE` — change to also import `constants` module, or just add `self._rate = MILEAGE_RATE`; the latter is simpler):

The import line is already `from constants import DEFAULT_ROUTES, MILEAGE_RATE` — just use `MILEAGE_RATE` here:
```python
self._rate: float = MILEAGE_RATE
```

**b) Add `set_mileage_rate` method (add after `_recalculate`):**

```python
def set_mileage_rate(self, rate: float) -> None:
    self._rate = rate
    self._recalculate()
```

**c) Update `_recalculate` to pass `self._rate` to `calculate_travel`:**

Find:
```python
    def _recalculate(self):
        legs = self._build_legs()
        result = calculate_travel(legs, self.roundtrip_radio.isChecked())
```

Replace with:
```python
    def _recalculate(self):
        legs = self._build_legs()
        result = calculate_travel(legs, self.roundtrip_radio.isChecked(), self._rate)
```

**d) Update `get_data` to use `self._rate`:**

Find:
```python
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

Replace with:
```python
        calc = calculate_travel(legs, roundtrip, self._rate)
        return {
            "mode": "driving",
            "legs": legs,
            "roundtrip": roundtrip,
            "total_miles": calc["total_miles"],
            "rate": self._rate,
            "total_amt": calc["total_amt"],
        }
```

- [ ] **Step 6: Update `ui/widgets/food_section.py`**

Make four changes:

**a) Change `_FoodDayRow.__init__` signature to accept `meal_rates`:**

Replace:
```python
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
```

With:
```python
class _FoodDayRow(QWidget):
    changed = pyqtSignal()

    def __init__(self, entry_date: date, meal_rates: dict, parent=None):
        super().__init__(parent)
        self.entry_date = entry_date
        self._meal_rates = meal_rates
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)

        layout.addWidget(QLabel(entry_date.strftime("%a %b %d")))

        self.breakfast_cb  = QCheckBox(f"Breakfast (${meal_rates['breakfast']:.0f})")
        self.lunch_cb      = QCheckBox(f"Lunch (${meal_rates['lunch']:.0f})")
        self.dinner_cb     = QCheckBox(f"Dinner (${meal_rates['dinner']:.0f})")
        self.incidentals_cb = QCheckBox(f"Incidentals (${meal_rates['incidentals']:.0f})")
```

**b) Update `_FoodDayRow.get_data` to pass `self._meal_rates` to `calculate_food_day`:**

Find:
```python
            "day_total": calculate_food_day(
                self.breakfast_cb.isChecked(),
                self.lunch_cb.isChecked(),
                self.dinner_cb.isChecked(),
                self.incidentals_cb.isChecked(),
            ),
```

Replace with:
```python
            "day_total": calculate_food_day(
                self.breakfast_cb.isChecked(),
                self.lunch_cb.isChecked(),
                self.dinner_cb.isChecked(),
                self.incidentals_cb.isChecked(),
                self._meal_rates,
            ),
```

**c) Update `FoodSection.__init__` to store `_meal_rates`, `_start`, and `_end`:**

Replace:
```python
    def __init__(self, parent=None):
        super().__init__(parent)
        self._day_rows: list[_FoodDayRow] = []
        self._setup_ui()
```

With:
```python
    def __init__(self, parent=None):
        super().__init__(parent)
        self._day_rows: list[_FoodDayRow] = []
        self._start: date | None = None
        self._end: date | None = None
        self._meal_rates: dict = dict(MEAL_RATES)
        self._setup_ui()
```

**d) Update `set_date_range` to store dates and pass `self._meal_rates` to each row; add `set_meal_rates`:**

Replace the entire `set_date_range` method:
```python
    def set_date_range(self, start: date | None, end: date | None):
        self._start = start
        self._end = end
        for row in self._day_rows:
            self._rows_layout.removeWidget(row)
            row.deleteLater()
        self._day_rows.clear()

        if not start or not end or start > end:
            self._subtotal_label.setText("Food subtotal: $0.00")
            return

        current = start
        while current <= end:
            row = _FoodDayRow(current, self._meal_rates)
            row.changed.connect(self._recalculate)
            self._rows_layout.addWidget(row)
            self._day_rows.append(row)
            current += timedelta(days=1)

        self._recalculate()
```

Add `set_meal_rates` method after `set_date_range`:
```python
    def set_meal_rates(self, rates: dict) -> None:
        self._meal_rates = rates
        self.set_date_range(self._start, self._end)
```

Also remove the now-unused `from constants import MEAL_RATES` import if `MEAL_RATES` is no longer referenced directly — but since `self._meal_rates: dict = dict(MEAL_RATES)` still uses it in `__init__`, keep the import.

- [ ] **Step 7: Run full test suite**

```bash
pytest -v
```

Expected: all 32 tests pass (no new tests added yet, just verifying no regressions).

- [ ] **Step 8: Commit**

```bash
git add food_calc.py tests/test_food_calc.py ui/widgets/travel_section.py ui/widgets/food_section.py
git commit -m "feat(settings): add rate setters to TravelSection and FoodSection"
```

---

### Task 3: TabSettings Widget

**Files:**
- Create: `ui/tab_settings.py`
- Create: `tests/test_tab_settings.py`

**Interfaces:**
- Consumes: `db.get_settings(db_path=None)`, `db.save_settings(rates, db_path=None)`, `constants.MILEAGE_RATE`, `constants.MEAL_RATES`
- Produces:
  - `TabSettings(QWidget)` — importable from `ui.tab_settings`
  - `TabSettings.settings_changed: pyqtSignal(float, dict)` — emitted on Save with `(mileage_rate, meal_rates_dict)`
  - `TabSettings._save_btn: QPushButton` — accessible for tests
  - `TabSettings._reset_btn: QPushButton` — accessible for tests

- [ ] **Step 1: Write six failing tests in `tests/test_tab_settings.py`**

Create `tests/test_tab_settings.py`:

```python
import pytest
from PyQt6.QtCore import Qt
import constants
import db
from ui.tab_settings import TabSettings


def test_spinboxes_show_defaults_on_first_run(qtbot, tmp_db):
    widget = TabSettings()
    qtbot.addWidget(widget)
    assert widget.mileage_spin.value() == pytest.approx(constants.MILEAGE_RATE)
    assert widget.breakfast_spin.value() == pytest.approx(constants.MEAL_RATES["breakfast"])
    assert widget.lunch_spin.value() == pytest.approx(constants.MEAL_RATES["lunch"])
    assert widget.dinner_spin.value() == pytest.approx(constants.MEAL_RATES["dinner"])
    assert widget.incidentals_spin.value() == pytest.approx(constants.MEAL_RATES["incidentals"])


def test_spinboxes_populated_from_saved_settings(qtbot, tmp_db):
    db.save_settings({
        "mileage_rate": 0.75, "breakfast": 25.0,
        "lunch": 27.0, "dinner": 38.0, "incidentals": 6.0,
    }, tmp_db)
    widget = TabSettings()
    qtbot.addWidget(widget)
    assert widget.mileage_spin.value() == pytest.approx(0.75)
    assert widget.dinner_spin.value() == pytest.approx(38.0)


def test_save_button_persists_to_db(qtbot, tmp_db):
    widget = TabSettings()
    qtbot.addWidget(widget)
    widget.mileage_spin.setValue(0.85)
    widget.dinner_spin.setValue(40.0)
    qtbot.mouseClick(widget._save_btn, Qt.MouseButton.LeftButton)
    saved = db.get_settings(tmp_db)
    assert saved["mileage_rate"] == pytest.approx(0.85)
    assert saved["dinner"] == pytest.approx(40.0)


def test_save_emits_settings_changed(qtbot, tmp_db):
    widget = TabSettings()
    qtbot.addWidget(widget)
    widget.mileage_spin.setValue(0.72)
    widget.breakfast_spin.setValue(21.0)
    received = []
    widget.settings_changed.connect(lambda m, r: received.append((m, r)))
    qtbot.mouseClick(widget._save_btn, Qt.MouseButton.LeftButton)
    assert len(received) == 1
    mileage_rate, meal_rates = received[0]
    assert mileage_rate == pytest.approx(0.72)
    assert meal_rates["breakfast"] == pytest.approx(21.0)
    assert "mileage_rate" not in meal_rates


def test_reset_to_defaults_restores_spinbox_values(qtbot, tmp_db):
    db.save_settings({
        "mileage_rate": 0.99, "breakfast": 50.0,
        "lunch": 55.0, "dinner": 66.0, "incidentals": 9.0,
    }, tmp_db)
    widget = TabSettings()
    qtbot.addWidget(widget)
    qtbot.mouseClick(widget._reset_btn, Qt.MouseButton.LeftButton)
    assert widget.mileage_spin.value() == pytest.approx(constants.MILEAGE_RATE)
    assert widget.breakfast_spin.value() == pytest.approx(constants.MEAL_RATES["breakfast"])


def test_reset_does_not_write_to_db(qtbot, tmp_db):
    db.save_settings({
        "mileage_rate": 0.99, "breakfast": 50.0,
        "lunch": 55.0, "dinner": 66.0, "incidentals": 9.0,
    }, tmp_db)
    widget = TabSettings()
    qtbot.addWidget(widget)
    qtbot.mouseClick(widget._reset_btn, Qt.MouseButton.LeftButton)
    saved = db.get_settings(tmp_db)
    assert saved["mileage_rate"] == pytest.approx(0.99)
```

- [ ] **Step 2: Run to verify tests fail**

```bash
pytest tests/test_tab_settings.py -v
```

Expected: ImportError — `ui.tab_settings` does not exist.

- [ ] **Step 3: Create `ui/tab_settings.py`**

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QDoubleSpinBox, QPushButton, QLabel,
)
from PyQt6.QtCore import pyqtSignal
import constants
import db


class TabSettings(QWidget):
    settings_changed = pyqtSignal(float, dict)  # mileage_rate, meal_rates

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.mileage_spin = QDoubleSpinBox()
        self.mileage_spin.setDecimals(4)
        self.mileage_spin.setRange(0.0001, 9.9999)
        form.addRow("Mileage Rate ($/mile):", self.mileage_spin)

        self.breakfast_spin = QDoubleSpinBox()
        self.breakfast_spin.setDecimals(2)
        self.breakfast_spin.setRange(0.00, 999.00)
        form.addRow("Breakfast ($):", self.breakfast_spin)

        self.lunch_spin = QDoubleSpinBox()
        self.lunch_spin.setDecimals(2)
        self.lunch_spin.setRange(0.00, 999.00)
        form.addRow("Lunch ($):", self.lunch_spin)

        self.dinner_spin = QDoubleSpinBox()
        self.dinner_spin.setDecimals(2)
        self.dinner_spin.setRange(0.00, 999.00)
        form.addRow("Dinner ($):", self.dinner_spin)

        self.incidentals_spin = QDoubleSpinBox()
        self.incidentals_spin.setDecimals(2)
        self.incidentals_spin.setRange(0.00, 999.00)
        form.addRow("Incidentals ($):", self.incidentals_spin)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        self._save_btn = QPushButton("Save")
        self._save_btn.clicked.connect(self._save)
        self._reset_btn = QPushButton("Reset to Defaults")
        self._reset_btn.clicked.connect(self._reset_to_defaults)
        btn_row.addWidget(self._save_btn)
        btn_row.addWidget(self._reset_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self._status_label = QLabel()
        self._status_label.setVisible(False)
        layout.addWidget(self._status_label)

        layout.addStretch()

    def _load(self):
        s = db.get_settings()
        self.mileage_spin.setValue(s["mileage_rate"])
        self.breakfast_spin.setValue(s["breakfast"])
        self.lunch_spin.setValue(s["lunch"])
        self.dinner_spin.setValue(s["dinner"])
        self.incidentals_spin.setValue(s["incidentals"])

    def _save(self):
        rates = {
            "mileage_rate": self.mileage_spin.value(),
            "breakfast":    self.breakfast_spin.value(),
            "lunch":        self.lunch_spin.value(),
            "dinner":       self.dinner_spin.value(),
            "incidentals":  self.incidentals_spin.value(),
        }
        try:
            db.save_settings(rates)
        except Exception as e:
            self._status_label.setText(f"Error saving settings: {e}")
            self._status_label.setStyleSheet("color: red;")
            self._status_label.setVisible(True)
            return
        self._status_label.setText("Settings saved.")
        self._status_label.setStyleSheet("color: green;")
        self._status_label.setVisible(True)
        meal_rates = {k: rates[k] for k in ("breakfast", "lunch", "dinner", "incidentals")}
        self.settings_changed.emit(rates["mileage_rate"], meal_rates)

    def _reset_to_defaults(self):
        self.mileage_spin.setValue(constants.MILEAGE_RATE)
        self.breakfast_spin.setValue(constants.MEAL_RATES["breakfast"])
        self.lunch_spin.setValue(constants.MEAL_RATES["lunch"])
        self.dinner_spin.setValue(constants.MEAL_RATES["dinner"])
        self.incidentals_spin.setValue(constants.MEAL_RATES["incidentals"])
        self._status_label.setVisible(False)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_tab_settings.py -v
```

Expected: all 6 pass.

- [ ] **Step 5: Run full suite**

```bash
pytest -v
```

Expected: all 39 tests pass (32 existing + 7 new: 1 food_calc + 6 settings widget).

- [ ] **Step 6: Commit**

```bash
git add ui/tab_settings.py tests/test_tab_settings.py
git commit -m "feat(settings): add TabSettings widget with save and reset"
```

---

### Task 4: Wire MainWindow and TabNewEntry

**Files:**
- Modify: `ui/main_window.py`
- Modify: `ui/tab_new_entry.py`

**Interfaces:**
- Consumes:
  - `TabSettings` from `ui.tab_settings` (Task 3)
  - `TabSettings.settings_changed: pyqtSignal(float, dict)`
  - `db.get_settings() -> dict[str, float]` (Task 1)
  - `TravelSection.set_mileage_rate(rate: float)` (Task 2)
  - `FoodSection.set_meal_rates(rates: dict)` (Task 2)

- [ ] **Step 1: Update `ui/tab_new_entry.py` — add `refresh_rates`**

Add `refresh_rates` as a new public method on `TabNewEntry`. Place it after `_on_dates_changed`:

```python
    def refresh_rates(self, mileage_rate: float, meal_rates: dict) -> None:
        self.travel_widget.set_mileage_rate(mileage_rate)
        self.food_widget.set_meal_rates(meal_rates)
```

No import changes needed — `TravelSection` and `FoodSection` already define the setter methods added in Task 2.

- [ ] **Step 2: Update `ui/main_window.py` — add Settings tab, load settings, wire signal**

Replace the entire contents of `ui/main_window.py`:

```python
from PyQt6.QtWidgets import QMainWindow, QTabWidget
import db
from ui.tab_new_entry import TabNewEntry
from ui.tab_history import TabHistory
from ui.tab_reports import TabReports
from ui.tab_settings import TabSettings


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new      = TabNewEntry()
        self.tab_history  = TabHistory()
        self.tab_reports  = TabReports()
        self.tab_settings = TabSettings()

        self.tabs.addTab(self.tab_new,      "New Entry")
        self.tabs.addTab(self.tab_history,  "History")
        self.tabs.addTab(self.tab_reports,  "Reports")
        self.tabs.addTab(self.tab_settings, "Settings")

        self.tab_new.trip_saved.connect(self.tab_history.refresh)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tab_settings.settings_changed.connect(self.tab_new.refresh_rates)

        s = db.get_settings()
        meal_rates = {k: s[k] for k in ("breakfast", "lunch", "dinner", "incidentals")}
        self.tab_new.refresh_rates(s["mileage_rate"], meal_rates)

    def _on_tab_changed(self, index: int):
        if self.tabs.widget(index) is self.tab_history:
            self.tab_history.refresh()
```

- [ ] **Step 3: Run the full test suite**

```bash
pytest -v
```

Expected: all 39 tests pass.

- [ ] **Step 4: Commit**

```bash
git add ui/main_window.py ui/tab_new_entry.py
git commit -m "feat(settings): wire Settings tab into MainWindow and TabNewEntry"
```

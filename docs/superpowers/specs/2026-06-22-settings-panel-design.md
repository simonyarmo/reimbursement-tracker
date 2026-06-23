# Settings Panel — Design Spec

**Date:** 2026-06-22
**Status:** Approved

---

## Overview

Add a Settings tab to the reimbursement tracker that lets the user edit the five reimbursement rates: mileage ($/mile), breakfast, lunch, dinner, and incidentals. Changes persist in SQLite and take effect immediately in the New Entry tab's live calculations. Historical trip records are unaffected.

---

## Architecture

- New `settings` table in the existing SQLite database (key/value, REAL values)
- Two new `db.py` functions: `get_settings` and `save_settings`
- New `ui/tab_settings.py` widget with a form, Save, and Reset to Defaults buttons
- `MainWindow` loads settings at startup and connects `TabSettings.settings_changed` to `TabNewEntry.refresh_rates`
- `TravelSection` and `FoodSection` gain setter methods to accept updated rates without being reconstructed

---

## Database

### New table (added to `init_db`)

```sql
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value REAL NOT NULL
);
```

### Keys and default values

| Key | Default |
|---|---|
| `mileage_rate` | `constants.MILEAGE_RATE` (0.70) |
| `breakfast` | `constants.MEAL_RATES["breakfast"]` (20.00) |
| `lunch` | `constants.MEAL_RATES["lunch"]` (22.00) |
| `dinner` | `constants.MEAL_RATES["dinner"]` (33.00) |
| `incidentals` | `constants.MEAL_RATES["incidentals"]` (5.00) |

### New db.py functions

```python
def get_settings(db_path=None) -> dict[str, float]:
    """Return all 5 rates. Falls back to constants defaults for any missing key."""

def save_settings(rates: dict[str, float], db_path=None) -> None:
    """Upsert all 5 rate keys."""
```

`get_settings` always returns all 5 keys. If a key is absent from the DB (e.g., first run), the constant default is used.

---

## UI: tab_settings.py

`TabSettings(QWidget)` — a straightforward form, no scroll area needed.

### Form fields

| Label | Widget | Decimals | Range |
|---|---|---|---|
| Mileage Rate ($/mile) | QDoubleSpinBox | 4 | 0.0001 – 9.9999 |
| Breakfast ($) | QDoubleSpinBox | 2 | 0.00 – 999.00 |
| Lunch ($) | QDoubleSpinBox | 2 | 0.00 – 999.00 |
| Dinner ($) | QDoubleSpinBox | 2 | 0.00 – 999.00 |
| Incidentals ($) | QDoubleSpinBox | 2 | 0.00 – 999.00 |

### Buttons

- **Save** — validates (all values > 0), calls `db.save_settings`, emits `settings_changed`, shows inline success label
- **Reset to Defaults** — resets spinboxes to `constants.py` values (does not save until user clicks Save)

### Signal

```python
settings_changed = pyqtSignal(float, dict)  # mileage_rate, meal_rates
```

### Inline feedback

A single `QLabel` below the buttons, initially hidden. Shows green "Settings saved." on success or red error text on failure.

### Load on show

`TabSettings.__init__` calls `db.get_settings()` to populate the spinboxes with current values.

---

## Rate Propagation

### MainWindow changes

1. Import `TabSettings`
2. Instantiate as the 4th tab: `self.tabs.addTab(self.tab_settings, "Settings")`
3. On startup: load settings and call `self.tab_new.refresh_rates(...)`:
   ```python
   s = db.get_settings()
   self.tab_new.refresh_rates(s["mileage_rate"], {k: s[k] for k in ("breakfast","lunch","dinner","incidentals")})
   ```
4. Connect signal:
   ```python
   self.tab_settings.settings_changed.connect(self.tab_new.refresh_rates)
   ```

### TabNewEntry changes

Add `refresh_rates(mileage_rate: float, meal_rates: dict)`:
```python
def refresh_rates(self, mileage_rate: float, meal_rates: dict) -> None:
    self.travel_widget.set_mileage_rate(mileage_rate)
    self.food_widget.set_meal_rates(meal_rates)
```

### TravelSection changes

Add `set_mileage_rate(rate: float)`:
- Stores `rate` in `self._rate`
- `get_data()` already reads from `self._rate`; `_recalculate()` uses it too
- Calls `_recalculate()` to update the displayed total

`_rate` must be initialized from `db.get_settings()["mileage_rate"]` in `__init__` (not hardcoded from `constants.MILEAGE_RATE`).

### FoodSection changes

Add `set_meal_rates(rates: dict)`:
- Stores `rates` in `self._meal_rates`
- Calls `set_date_range(self._start, self._end)` to regenerate rows with updated checkbox labels and recomputed totals

`_meal_rates` must be initialized from `db.get_settings()` in `__init__`.

---

## Historical Records

No migration needed. Historical data is unaffected:
- `travel.rate` stores the rate used at the time of each trip save — already per-record
- `food_entries.day_total` stores the computed total at save time

Changing settings only affects future entries.

---

## Testing

### test_db.py additions

- `get_settings` returns all 5 constant defaults when table is empty
- `save_settings` persists values; subsequent `get_settings` returns them
- Partial save (only some keys) still returns defaults for missing keys

### test_settings_widget.py (new, pytest-qt)

- Spinboxes populated from DB on init
- Save button calls `db.save_settings` with correct values
- Reset to Defaults restores constant values in spinboxes (no DB write)
- `settings_changed` signal emitted on save with correct values

---

## Out of Scope

- Per-trip rate overrides (rates are global settings only)
- Audit log of rate changes
- Import/export of settings

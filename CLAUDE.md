# Reimbursement Tracker

A local desktop app for tracking contract job reimbursements (driving, food, hotel). Built with PyQt6, backed by SQLite, with on-demand xlsx export via openpyxl.

## Tech Stack

- **Python 3.11+**
- **PyQt6 6.6+** — UI
- **SQLite** (`sqlite3` stdlib) — source of truth
- **openpyxl 3.1+** — xlsx export
- **pytest 8+ / pytest-qt 4.4+** — testing
- **PyInstaller** — packaging (produces `.app` on Mac, `.exe` on Windows)

## Project Structure

```
reimbursements/
├── main.py                        # Entry point
├── constants.py                   # Rates, default routes, data paths
├── db.py                          # SQLite CRUD
├── travel_calc.py                 # Pure functions: mileage calculation
├── food_calc.py                   # Pure functions: food totals
├── ui/
│   ├── main_window.py             # QMainWindow with 3-tab QTabWidget
│   ├── tab_new_entry.py           # New Entry tab
│   ├── tab_history.py             # History tab
│   ├── tab_reports.py             # Reports tab
│   └── widgets/
│       ├── collapsible_section.py # Reusable collapsible section widget
│       ├── travel_section.py      # Driving form with route + calc
│       ├── food_section.py        # Per-day meal checkboxes
│       └── hotel_section.py       # Hotel name, cost, receipt
├── export/
│   └── xlsx_exporter.py           # generate_report(trips, path)
├── tests/
│   ├── conftest.py                # tmp_db fixture
│   ├── test_constants.py
│   ├── test_travel_calc.py
│   ├── test_food_calc.py
│   ├── test_db.py
│   └── test_xlsx_exporter.py
└── requirements.txt
```

## Run & Test

```bash
pip install -r requirements.txt
python main.py          # launch the app
pytest -v               # run all tests
```

## Data Storage

- **DB:** `~/.laurel-reimbursements/reimbursements.db`
- **Receipts:** `~/.laurel-reimbursements/receipts/`
- Both are created automatically on first launch by `main.py`

## Reimbursement Rates

Always read from `constants.py` — never hardcode in UI or business logic.

| Item         | Rate         |
|--------------|--------------|
| Driving      | $0.70/mile   |
| Breakfast    | $20.00       |
| Lunch        | $22.00       |
| Dinner       | $33.00       |
| Incidentals  | $5.00        |
| Hotel        | Actual cost  |

Default routes: Dallas→Houston (251 mi), Austin→Houston (153 mi)

## Key Conventions

- **`pathlib.Path` for all file paths** — no hardcoded `/` or `\`
- **All dates as ISO 8601 strings** (`YYYY-MM-DD`) in SQLite
- **All money as `float`** in SQLite (REAL columns)
- **Business logic is pure functions** in `travel_calc.py` and `food_calc.py` — fully unit-tested, no Qt imports
- **UI widgets are thin** — they call calc functions and pass data to `db.py`
- **No Mac-specific APIs** — cross-platform from day one (primary dev on Mac, also targets Windows)

## Architecture Notes

- `db.py` functions accept an optional `db_path` parameter for test injection (tests pass `tmp_path / "test.db"`)
- `legs` field in the `travel` table is stored as a JSON string; `db.get_trip_detail` deserializes it back to a list
- The `trip_saved` signal on `TabNewEntry` triggers `TabHistory.refresh()` automatically
- Switching to the History tab also calls `refresh()` via `MainWindow._on_tab_changed`

## Design Spec & Plan

- Spec: `docs/superpowers/specs/2026-06-22-reimbursement-tracker-design.md`
- Plan: `docs/superpowers/plans/2026-06-22-reimbursement-tracker.md`

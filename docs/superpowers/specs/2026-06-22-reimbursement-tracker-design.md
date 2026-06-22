# Reimbursement Tracker — Design Spec

**Date:** 2026-06-22
**Status:** Approved

---

## Overview

A local desktop application for tracking contract job reimbursements across three categories: driving, food, and hotel. Data is persisted in a local SQLite database. XLSX reports are generated on demand. The app runs on macOS (primary dev target) and Windows (cross-platform from day one).

---

## Tech Stack

- **Language:** Python 3.11+
- **UI:** PyQt6
- **Database:** SQLite via Python's built-in `sqlite3`
- **Excel export:** openpyxl
- **Packaging:** PyInstaller (produces `.app` on Mac, `.exe` on Windows)
- **File paths:** `pathlib.Path` throughout — no hardcoded separators

---

## Data Storage

**Database location:** `~/.laurel-reimbursements/reimbursements.db`
**Receipts folder:** `~/.laurel-reimbursements/receipts/`

Both are created automatically on first launch.

### Schema

```sql
CREATE TABLE trips (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    start_date  TEXT NOT NULL,  -- ISO 8601: YYYY-MM-DD
    end_date    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE travel (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id     INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    mode        TEXT NOT NULL,  -- 'driving' (future: 'flight', 'bus')
    legs        TEXT NOT NULL,  -- JSON array of {from, to, miles}
    roundtrip   INTEGER NOT NULL DEFAULT 0,  -- 0 or 1
    total_miles REAL NOT NULL,
    rate        REAL NOT NULL DEFAULT 0.70,
    total_amt   REAL NOT NULL
);

CREATE TABLE food_entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id     INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    entry_date  TEXT NOT NULL,  -- ISO 8601: YYYY-MM-DD
    breakfast   INTEGER NOT NULL DEFAULT 1,  -- 0 or 1
    lunch       INTEGER NOT NULL DEFAULT 1,
    dinner      INTEGER NOT NULL DEFAULT 1,
    incidentals INTEGER NOT NULL DEFAULT 1,
    day_total   REAL NOT NULL
);

CREATE TABLE hotel (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id         INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    hotel_name      TEXT,       -- optional
    total_cost      REAL NOT NULL,
    receipt_file    TEXT,       -- filename in receipts folder, NULL if waived
    no_receipt      INTEGER NOT NULL DEFAULT 0  -- 1 if waived
);
```

---

## Reimbursement Rates

| Category     | Item         | Amount   |
|--------------|--------------|----------|
| Driving      | Per mile     | $0.70    |
| Food         | Breakfast    | $20.00   |
| Food         | Lunch        | $22.00   |
| Food         | Dinner       | $33.00   |
| Food         | Incidentals  | $5.00    |
| Food         | Daily max    | $80.00   |
| Hotel        | Per night    | Actual cost (fully reimbursed) |

Rates are defined as constants in the codebase (`constants.py`) so they can be updated without hunting through UI code.

---

## Application Window

**Size:** ~900×700px, resizable
**Title:** Reimbursement Tracker

Three tabs at the top:

1. New Entry
2. History
3. Reports

---

## Tab 1 — New Entry

### Dates Section
- Start Date picker
- End Date picker
- Changing either date regenerates the food rows

### Travel Section (collapsible)
- Checkbox: **Driving** — enables the travel form below
  - Future placeholders: Flight, Bus (visible but disabled/grayed out)
- **Route dropdown** (shown when Driving is checked):
  - Dallas → Houston (251 mi)
  - Austin → Houston (153 mi)
  - Custom (reveals: From text field, To text field, Miles number field)
- **Trip type** radio buttons:
  - Roundtrip — doubles the miles
  - Multi-city — replaces dropdown with a leg list; "+ Add Leg" button adds rows of {From, To, Miles}
- Read-only calculated display: total miles × $0.70 = **$X.XX**

### Food Section (collapsible)
- One row per calendar day between Start and End Date (inclusive)
- Each row: `[Date label] [☑ Breakfast $20] [☑ Lunch $22] [☑ Dinner $33] [☑ Incidentals $5]`
- All four checkboxes pre-checked by default
- Running subtotal shown at the bottom of the section

### Hotel Section (collapsible)
- **Hotel Name** — optional text field
- **Total Cost** — number field (required)
- **Receipt** — file picker button; shows thumbnail of selected image
- **No receipt available** checkbox — when checked, image requirement is waived
- Read-only total display

### Submit
- **Submit** button at the bottom of the form
- Validates required fields (total cost, receipt or no-receipt waiver)
- Saves trip + travel + food + hotel rows to SQLite
- Copies receipt image (if provided) into `~/.laurel-reimbursements/receipts/`
- Clears and resets the form on success
- Shows inline error messages for validation failures (not modal popups)

---

## Tab 2 — History

- Scrollable table, one row per trip, sorted by start date (oldest first)
- Columns: Date Range | Travel $ | Food $ | Hotel $ | Grand Total
- Clicking a row expands it inline to show:
  - Travel: mode, route legs, miles, rate, total
  - Food: one sub-row per day with individual meal breakdown
  - Hotel: hotel name, total cost, receipt thumbnail (if available)
- Expanded row includes a **Delete** button
  - Confirmation dialog before deletion
  - Deletes the trip and all cascading rows from SQLite
  - Removes associated receipt file from disk

---

## Tab 3 — Reports

- **Period toggle:** Month | Year
  - Month: month dropdown + year spinner
  - Year: year spinner only
- **Generate Report** button
- On click:
  - Queries SQLite for all trips whose start_date falls within the selected period
  - Writes an xlsx file with four sheets (see below)
  - Saves to Desktop as `Reimbursements_[MMM_YYYY].xlsx` or `Reimbursements_[YYYY].xlsx`
  - Shows success dialog with full save path

### XLSX Structure

**Sheet 1 — Summary**
Columns: Date Range | Travel $ | Food $ | Hotel $ | Grand Total
One row per trip + a totals row at the bottom.

**Sheet 2 — Travel**
Columns: Date | Route | Miles | Rate | Amount

**Sheet 3 — Food**
Columns: Date | Breakfast | Lunch | Dinner | Incidentals | Day Total
One row per day across all trips in the period.

**Sheet 4 — Hotel**
Columns: Date Range | Hotel Name | Total Cost | Receipt File

---

## Project Structure

```
reimbursements/
├── main.py                  # Entry point — launches QApplication
├── constants.py             # Rates, default routes, DB/receipts paths
├── db.py                    # SQLite connection, schema init, CRUD functions
├── ui/
│   ├── main_window.py       # QMainWindow with tab widget
│   ├── tab_new_entry.py     # New Entry tab widget
│   ├── tab_history.py       # History tab widget
│   ├── tab_reports.py       # Reports tab widget
│   └── widgets/
│       ├── travel_section.py
│       ├── food_section.py
│       └── hotel_section.py
├── export/
│   └── xlsx_exporter.py     # openpyxl report generation
├── docs/
│   └── superpowers/specs/
│       └── 2026-06-22-reimbursement-tracker-design.md
└── requirements.txt         # PyQt6, openpyxl
```

---

## Error Handling

- Validation errors shown as red inline labels beneath the relevant field, not modal dialogs
- DB errors logged to stderr; user sees a non-blocking status bar message
- Missing receipts folder auto-created on launch; no user action needed
- xlsx save failure (e.g., Desktop path not writable) shows an error dialog with the path so the user can investigate

---

## Out of Scope (for now)

- Flight and Bus travel modes
- Editing past entries (delete + re-enter)
- Cloud sync or backup
- Multi-user support
- PDF export

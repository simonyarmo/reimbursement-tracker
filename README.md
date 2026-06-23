# Reimbursement Tracker

A local desktop app for tracking contract job reimbursements — driving, food, and hotel. Built with Python and PyQt6, backed by SQLite, with on-demand PDF report export.

## Features

- **New Entry tab** — log a trip with driving (mileage calc), per-day meals, and hotel (with receipt photo)
- **History tab** — browse all past trips sorted by date
- **Reports tab** — generate a PDF report for a month or full year, saved to your Desktop; includes a Summary, Travel, Food, and Hotel table followed by one page per receipt image
- **Settings tab** — adjust reimbursement rates (mileage, breakfast, lunch, dinner, incidentals)

## Default Rates

| Item | Rate |
|---|---|
| Driving | $0.70 / mile |
| Breakfast | $20.00 |
| Lunch | $22.00 |
| Dinner | $33.00 |
| Incidentals | $5.00 |
| Hotel | Actual cost |

Default routes: Dallas → Houston (251 mi), Austin → Houston (153 mi).

## Data Storage

All data is stored locally on your machine:

| Path | Contents |
|---|---|
| `~/.laurel-reimbursements/reimbursements.db` | SQLite database |
| `~/.laurel-reimbursements/receipts/` | Receipt images |

Both are created automatically on first launch.

---

## Setup

### Requirements

- Python 3.11+
- pip

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the app

```bash
python main.py
```

### Run tests

```bash
pytest -v
```

---

## Compiling to a Standalone App

Use [PyInstaller](https://pyinstaller.org) to package the app into a single executable with no Python installation required.

### Install PyInstaller

```bash
pip install pyinstaller
```

### Build (macOS → `.app`)

```bash
pyinstaller --windowed --name "ReimbursementTracker" main.py
```

The app is written to `dist/ReimbursementTracker.app`. Zip it and share it.

### Build (Windows → `.exe`)

Run the same command on a Windows machine:

```bash
pyinstaller --windowed --name "ReimbursementTracker" main.py
```

Output: `dist/ReimbursementTracker.exe`.

### Notes on distribution

- Build on the **same OS and architecture** as your target machine (Mac → Mac, Windows → Windows).
- Build on the **oldest macOS version** you want to support — a binary built on macOS 14 will not run on macOS 12.
- Each recipient gets their own isolated data in their own `~/.laurel-reimbursements/` folder.

---

## Project Structure

```
reimbursements/
├── main.py                  # Entry point
├── constants.py             # Rates, default routes, data paths
├── db.py                    # SQLite CRUD
├── travel_calc.py           # Pure mileage calculation
├── food_calc.py             # Pure food total calculation
├── ui/
│   ├── main_window.py       # Main window with tab layout
│   ├── tab_new_entry.py     # New Entry tab
│   ├── tab_history.py       # History tab
│   ├── tab_reports.py       # Reports tab
│   ├── tab_settings.py      # Settings tab
│   └── widgets/
│       ├── collapsible_section.py
│       ├── travel_section.py
│       ├── food_section.py
│       └── hotel_section.py
├── export/
│   ├── pdf_exporter.py      # PDF report generator (fpdf2)
│   └── xlsx_exporter.py     # Excel report generator (openpyxl)
└── tests/
```

## Tech Stack

- **PyQt6** — UI
- **SQLite** (stdlib) — data storage
- **fpdf2** — PDF export
- **openpyxl** — Excel export
- **pytest / pytest-qt** — testing
- **PyInstaller** — packaging

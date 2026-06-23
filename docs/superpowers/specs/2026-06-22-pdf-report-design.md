# PDF Report Export — Design Spec

**Date:** 2026-06-22
**Status:** Approved

---

## Overview

Replace the xlsx report with a PDF report that includes all four data tables (Summary, Travel, Food, Hotel) followed by one page per receipt image. The PDF is generated on demand from the Reports tab, saved to the Desktop, and named identically to the previous xlsx files but with a `.pdf` extension.

---

## Motivation

Receipt images cannot be embedded in xlsx. A PDF allows the data tables and receipt images to live in a single shareable document suitable for expense submission.

---

## Tech Stack Addition

- **fpdf2 3.x** — pure Python, no system dependencies, cross-platform image embedding

Add to `requirements.txt`:
```
fpdf2>=3.0
```

---

## File Changes

| File | Change |
|---|---|
| `export/pdf_exporter.py` | **Create** — `generate_report(trips, output_path)` |
| `ui/tab_reports.py` | Switch import and filename extension to `.pdf` |
| `requirements.txt` | Add `fpdf2>=3.0` |
| `export/xlsx_exporter.py` | **No change** — kept as-is; existing tests remain valid |

---

## PDF Structure

One continuous document per report. Sections appear in this order:

### 1. Title

Centered at the top of the first page:

```
Reimbursement Report
June 2026          (or "2026" for year reports)
```

Font: bold, 16pt for the main title; 12pt for the period subtitle.

### 2. Summary Table

Columns: **Date Range | Travel $ | Food $ | Hotel $ | Grand Total $**

One row per trip, plus a bold **TOTAL** row at the bottom.

### 3. Travel Table

Columns: **Date Range | Route | Miles | Rate | Amount $**

One row per trip that has travel. Trips with no travel are skipped.
Route format: `Dallas, TX→Houston, TX (roundtrip)` — same as existing xlsx output.

### 4. Food Table

Columns: **Date | Breakfast $ | Lunch $ | Dinner $ | Incidentals $ | Day Total $**

One row per food entry across all trips in the period.

### 5. Hotel Table

Columns: **Date Range | Hotel Name | Total Cost $**

One row per trip that has hotel. Trips with no hotel are skipped. Receipt filename column is omitted (receipts are shown as images at the end).

### 6. Receipt Pages

One page per receipt image. Each page contains:
- A label at the top: **"Receipt — [start_date] – [end_date] — [hotel_name or 'Hotel']"**
- The receipt image centered on the page, scaled to fit within the printable area while preserving aspect ratio

Trips are included only if `hotel.receipt_file` is not None. Trips with `no_receipt=True` or no hotel are skipped silently.

Receipt images are read from `constants.RECEIPTS_DIR / receipt_file`.

If a receipt file is missing from disk (deleted manually), that receipt page is skipped with no error.

---

## Table Styling

- Header row: bold text, light gray background (`#D9E1F2`)
- Column widths: fixed per table (chosen to fit standard A4/Letter portrait)
- Font: Helvetica, 9pt for table body, 10pt bold for headers
- No borders on data cells — use alternating row shading (white / very light gray `#F5F5F5`) for readability

---

## `generate_report` Signature

```python
def generate_report(trips: list[dict], output_path: Path) -> None:
    """Write a PDF report to output_path. trips is the list returned by db.get_trips_for_period."""
```

Same signature as `xlsx_exporter.generate_report` so `tab_reports.py` only needs to change the import and filename.

---

## `tab_reports.py` Changes

1. Replace `from export.xlsx_exporter import generate_report` with `from export.pdf_exporter import generate_report`
2. Change filename from `.xlsx` to `.pdf`:
   - `Reimbursements_{MonthName}_{Year}.pdf`
   - `Reimbursements_{Year}.pdf`

No other changes to `tab_reports.py`.

---

## Error Handling

- If `output_path` cannot be written (disk full, permissions): the existing `OSError` catch in `tab_reports.py` handles it — no change needed there.
- Missing receipt file on disk: skip that receipt page silently (no dialog, no crash).

---

## Testing

### `tests/test_pdf_exporter.py` (new)

Pure Python tests — no Qt required.

- `test_generate_report_creates_file` — output file exists and is non-empty after `generate_report`
- `test_no_trips_raises_no_error` — empty trips list produces a valid (minimal) PDF
- `test_report_with_no_receipts` — trips with `hotel.receipt_file = None` produce a PDF without crashing
- `test_report_with_missing_receipt_file` — receipt_file set but file absent on disk; report still generated

### Existing tests

`tests/test_xlsx_exporter.py` — unchanged, all pass.

---

## Out of Scope

- Keeping xlsx as a download option alongside PDF
- Custom page margins or paper size selection
- Digital signatures or PDF metadata
- Table of contents or page numbers

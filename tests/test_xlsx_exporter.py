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


def test_no_hotel_hotel_sheet_has_only_header(tmp_path):
    """When hotel is None, Hotel sheet should have only a header row (no data rows)."""
    trips = [{
        "id": 3, "start_date": "2026-06-10", "end_date": "2026-06-10",
        "travel": None,
        "food": [{"entry_date": "2026-06-10", "breakfast": True, "lunch": True,
                  "dinner": False, "incidentals": False, "day_total": 42.0}],
        "hotel": None,
    }]
    out = tmp_path / "report3.xlsx"
    generate_report(trips, out)
    ws = load_workbook(str(out))["Hotel"]
    rows = list(ws.iter_rows(values_only=True))
    # Only the header row, no data rows
    assert len(rows) == 1
    assert rows[0][0] == "Date Range"


def test_no_hotel_summary_hotel_total_is_zero(tmp_path):
    """When hotel is None, Summary sheet should show hotel_total as 0."""
    trips = [{
        "id": 4, "start_date": "2026-06-15", "end_date": "2026-06-15",
        "travel": None,
        "food": [{"entry_date": "2026-06-15", "breakfast": True, "lunch": False,
                  "dinner": False, "incidentals": False, "day_total": 20.0}],
        "hotel": None,
    }]
    out = tmp_path / "report4.xlsx"
    generate_report(trips, out)
    ws = load_workbook(str(out))["Summary"]
    rows = list(ws.iter_rows(values_only=True))
    # data row (index 1): hotel column (index 3) should be 0
    assert rows[1][3] == 0
    # TOTAL row: hotel column should also be 0
    assert rows[-1][3] == 0

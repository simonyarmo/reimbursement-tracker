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
        cell.fill = PatternFill("solid", fgColor="FFD9E1F2")


def _write_summary(ws, trips: list[dict]):
    _header(ws, ["Date Range", "Travel $", "Food $", "Hotel $", "Grand Total $"])
    t_sum = f_sum = h_sum = g_sum = 0.0
    for trip in trips:
        t = round(trip["travel"]["total_amt"], 2) if trip.get("travel") else 0
        f = round(sum(e["day_total"] for e in trip.get("food", [])), 2)
        h = round(trip["hotel"]["total_cost"], 2) if trip.get("hotel") else 0
        g = round(t + f + h, 2)
        ws.append([f"{trip['start_date']} – {trip['end_date']}", t, f, h, g])
        t_sum += t
        f_sum += f
        h_sum += h
        g_sum += g
    ws.append(["TOTAL", round(t_sum, 2), round(f_sum, 2), round(h_sum, 2), round(t_sum + f_sum + h_sum, 2)])
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)


def _write_travel(ws, trips: list[dict]):
    _header(ws, ["Date Range", "Route", "Miles", "Rate", "Amount $"])
    for trip in trips:
        if not trip.get("travel"):
            continue
        t = trip["travel"]
        legs = " + ".join(
            f"{leg['from_city']}→{leg['to_city']}" for leg in t["legs"]
        )
        rt = " (roundtrip)" if t["roundtrip"] else ""
        ws.append([
            f"{trip['start_date']} – {trip['end_date']}",
            f"{legs}{rt}",
            t["total_miles"],
            t["rate"],
            round(t["total_amt"], 2),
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

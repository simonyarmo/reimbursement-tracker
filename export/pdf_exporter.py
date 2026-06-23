from pathlib import Path
from fpdf import FPDF
import constants

_HDR_FILL = (217, 225, 242)   # #D9E1F2
_ALT_FILL = (245, 245, 245)   # #F5F5F5
_ROW_H = 6
_HDR_H = 7


def _sanitize_text(text: str) -> str:
    """Convert unicode characters to latin-1 compatible equivalents."""
    text = text.replace("—", " - ")  # em-dash to spaced hyphen
    text = text.replace("–", "-")  # en-dash to hyphen
    text = text.replace("→", "->")  # right arrow to hyphen-greater
    return text


def generate_report(trips: list[dict], output_path: Path) -> None:
    pdf = FPDF()
    pdf.set_margins(10, 10, 10)
    pdf.set_auto_page_break(auto=True, margin=10)
    pdf.add_page()

    stem = output_path.stem  # e.g. "Reimbursements_June_2026"
    period = stem.split("_", 1)[1].replace("_", " ") if "_" in stem else ""
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.cell(0, 10, _sanitize_text("Reimbursement Report"), new_x="LMARGIN", new_y="NEXT", align="C")
    if period:
        pdf.set_font("Helvetica", size=12)
        pdf.cell(0, 8, _sanitize_text(period), new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(6)

    _write_section(pdf, "Summary", lambda: _write_summary(pdf, trips))
    _write_section(pdf, "Travel",  lambda: _write_travel(pdf, trips))
    _write_section(pdf, "Food",    lambda: _write_food(pdf, trips))
    _write_section(pdf, "Hotel",   lambda: _write_hotel(pdf, trips))
    _write_receipts(pdf, trips)

    pdf.output(str(output_path))


def _write_section(pdf: FPDF, title: str, body_fn) -> None:
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 8, _sanitize_text(title), new_x="LMARGIN", new_y="NEXT")
    body_fn()
    pdf.ln(6)


def _hdr_row(pdf: FPDF, cols: list[tuple[str, float]]) -> None:
    pdf.set_font("Helvetica", style="B", size=10)
    pdf.set_fill_color(*_HDR_FILL)
    for label, w in cols:
        pdf.cell(w, _HDR_H, _sanitize_text(label), fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", size=9)


def _data_row(pdf: FPDF, vals: list, widths: list[float], alt: bool) -> None:
    pdf.set_fill_color(*(_ALT_FILL if alt else (255, 255, 255)))
    for v, w in zip(vals, widths):
        pdf.cell(w, _ROW_H, _sanitize_text(str(v)), fill=True)
    pdf.ln()


def _write_summary(pdf: FPDF, trips: list[dict]) -> None:
    cols = [
        ("Date Range", 70), ("Travel $", 30), ("Food $", 30),
        ("Hotel $", 30), ("Grand Total $", 30),
    ]
    _hdr_row(pdf, cols)
    widths = [c[1] for c in cols]
    t_sum = f_sum = h_sum = 0.0
    for i, trip in enumerate(trips):
        t = round(trip["travel"]["total_amt"], 2) if trip.get("travel") else 0.0
        f = round(sum(e["day_total"] for e in trip.get("food", [])), 2)
        h = round(trip["hotel"]["total_cost"], 2) if trip.get("hotel") else 0.0
        _data_row(pdf, [
            f"{trip['start_date']} – {trip['end_date']}",
            f"${t:.2f}", f"${f:.2f}", f"${h:.2f}",
            f"${round(t + f + h, 2):.2f}",
        ], widths, i % 2 == 1)
        t_sum += t
        f_sum += f
        h_sum += h
    # TOTAL row — bold + header fill
    pdf.set_font("Helvetica", style="B", size=9)
    pdf.set_fill_color(*_HDR_FILL)
    for v, w in zip([
        "TOTAL",
        f"${round(t_sum, 2):.2f}",
        f"${round(f_sum, 2):.2f}",
        f"${round(h_sum, 2):.2f}",
        f"${round(t_sum + f_sum + h_sum, 2):.2f}",
    ], widths):
        pdf.cell(w, _ROW_H, v, fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", size=9)


def _write_travel(pdf: FPDF, trips: list[dict]) -> None:
    cols = [
        ("Date Range", 50), ("Route", 80), ("Miles", 20),
        ("Rate", 20), ("Amount $", 20),
    ]
    _hdr_row(pdf, cols)
    widths = [c[1] for c in cols]
    i = 0
    for trip in trips:
        if not trip.get("travel"):
            continue
        t = trip["travel"]
        legs_str = " + ".join(
            f"{leg['from_city']}→{leg['to_city']}" for leg in t["legs"]
        )
        if t["roundtrip"]:
            legs_str += " (roundtrip)"
        _data_row(pdf, [
            f"{trip['start_date']} – {trip['end_date']}",
            legs_str,
            f"{int(round(t['total_miles']))}",
            f"${t['rate']:.2f}",
            f"${round(t['total_amt'], 2):.2f}",
        ], widths, i % 2 == 1)
        i += 1


def _write_food(pdf: FPDF, trips: list[dict]) -> None:
    cols = [
        ("Date", 25), ("Breakfast $", 32), ("Lunch $", 30),
        ("Dinner $", 30), ("Incidentals $", 33), ("Day Total $", 40),
    ]
    _hdr_row(pdf, cols)
    widths = [c[1] for c in cols]
    i = 0
    for trip in trips:
        for entry in trip.get("food", []):
            _data_row(pdf, [
                entry["entry_date"],
                f"${constants.MEAL_RATES['breakfast']:.2f}" if entry["breakfast"] else "$0.00",
                f"${constants.MEAL_RATES['lunch']:.2f}"     if entry["lunch"]      else "$0.00",
                f"${constants.MEAL_RATES['dinner']:.2f}"    if entry["dinner"]     else "$0.00",
                f"${constants.MEAL_RATES['incidentals']:.2f}" if entry["incidentals"] else "$0.00",
                f"${entry['day_total']:.2f}",
            ], widths, i % 2 == 1)
            i += 1


def _write_hotel(pdf: FPDF, trips: list[dict]) -> None:
    cols = [("Date Range", 60), ("Hotel Name", 90), ("Total Cost $", 40)]
    _hdr_row(pdf, cols)
    widths = [c[1] for c in cols]
    i = 0
    for trip in trips:
        if not trip.get("hotel"):
            continue
        h = trip["hotel"]
        _data_row(pdf, [
            f"{trip['start_date']} – {trip['end_date']}",
            h["hotel_name"] or "",
            f"${h['total_cost']:.2f}",
        ], widths, i % 2 == 1)
        i += 1


def _write_receipts(pdf: FPDF, trips: list[dict]) -> None:
    for trip in trips:
        if not trip.get("hotel"):
            continue
        receipt_file = trip["hotel"].get("receipt_file")
        if not receipt_file:
            continue
        receipt_path = constants.RECEIPTS_DIR / receipt_file
        if not receipt_path.exists():
            continue
        pdf.add_page()
        hotel_name = trip["hotel"].get("hotel_name") or "Hotel"
        label = (
            f"Receipt — {trip['start_date']} – {trip['end_date']}"
            f" — {hotel_name}"
        )
        pdf.set_font("Helvetica", style="B", size=11)
        pdf.cell(0, 10, _sanitize_text(label), new_x="LMARGIN", new_y="NEXT")
        pdf.image(str(receipt_path), x=20, w=170)

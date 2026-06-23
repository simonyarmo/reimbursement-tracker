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

    def refresh_rates(self, mileage_rate: float, meal_rates: dict) -> None:
        self.travel_widget.set_mileage_rate(mileage_rate)
        self.food_widget.set_meal_rates(meal_rates)

    def _submit(self):
        self._error_label.setVisible(False)

        start_py = self.start_date.date().toPyDate()
        end_py   = self.end_date.date().toPyDate()
        if end_py < start_py:
            self._error_label.setText("End date must be on or after start date.")
            self._error_label.setVisible(True)
            return

        hotel_error = self.hotel_widget.validate()
        if hotel_error:
            self._error_label.setText(hotel_error)
            self._error_label.setVisible(True)
            return

        start = self.start_date.date().toString("yyyy-MM-dd")
        end = self.end_date.date().toString("yyyy-MM-dd")
        trip_id = db.save_trip(start, end)

        try:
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
            if hotel is not None:
                receipt_filename = None
                if hotel["receipt_path"]:
                    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
                    dest = RECEIPTS_DIR / f"receipt_{trip_id}{hotel['receipt_path'].suffix}"
                    try:
                        shutil.copy2(hotel["receipt_path"], dest)
                        receipt_filename = dest.name
                    except OSError as e:
                        self._error_label.setText(f"Could not copy receipt: {e}")
                        self._error_label.setVisible(True)
                        db.delete_trip(trip_id)
                        return
                db.save_hotel(
                    trip_id, hotel["hotel_name"], hotel["total_cost"],
                    receipt_filename, hotel["no_receipt"]
                )
        except Exception:
            db.delete_trip(trip_id)
            raise

        self._reset_form()
        self.trip_saved.emit()

    def _reset_form(self):
        today = QDate.currentDate()
        self.start_date.setDate(today)
        self.end_date.setDate(today)
        self.travel_widget.driving_cb.setChecked(False)
        self.hotel_widget.reset()
        self._on_dates_changed()

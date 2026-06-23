from datetime import date, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QLabel, QScrollArea,
)
from PyQt6.QtCore import pyqtSignal
from constants import MEAL_RATES
from food_calc import calculate_food_day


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

        for cb in (self.breakfast_cb, self.lunch_cb, self.dinner_cb, self.incidentals_cb):
            cb.setChecked(True)
            cb.toggled.connect(self.changed)
            layout.addWidget(cb)

        layout.addStretch()

    def get_data(self) -> dict:
        return {
            "entry_date": self.entry_date.isoformat(),
            "breakfast":   self.breakfast_cb.isChecked(),
            "lunch":       self.lunch_cb.isChecked(),
            "dinner":      self.dinner_cb.isChecked(),
            "incidentals": self.incidentals_cb.isChecked(),
            "day_total": calculate_food_day(
                self.breakfast_cb.isChecked(),
                self.lunch_cb.isChecked(),
                self.dinner_cb.isChecked(),
                self.incidentals_cb.isChecked(),
                self._meal_rates,
            ),
        }


class FoodSection(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._day_rows: list[_FoodDayRow] = []
        self._start: date | None = None
        self._end: date | None = None
        self._meal_rates: dict = dict(MEAL_RATES)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(2)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._rows_container)
        scroll.setMaximumHeight(260)
        layout.addWidget(scroll)

        self._subtotal_label = QLabel("Food subtotal: $0.00")
        layout.addWidget(self._subtotal_label)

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

    def set_meal_rates(self, rates: dict) -> None:
        self._meal_rates = rates
        self.set_date_range(self._start, self._end)

    def _recalculate(self):
        total = sum(row.get_data()["day_total"] for row in self._day_rows)
        self._subtotal_label.setText(f"Food subtotal: ${total:.2f}")
        self.changed.emit()

    def get_data(self) -> list[dict]:
        return [row.get_data() for row in self._day_rows]

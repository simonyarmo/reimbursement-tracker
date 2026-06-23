from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QCheckBox, QComboBox,
    QLabel, QLineEdit, QDoubleSpinBox, QRadioButton, QButtonGroup, QPushButton,
)
from PyQt6.QtCore import pyqtSignal
from constants import DEFAULT_ROUTES, MILEAGE_RATE
from travel_calc import calculate_travel


class _LegRow(QWidget):
    changed = pyqtSignal()
    remove_requested = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.from_field = QLineEdit()
        self.from_field.setPlaceholderText("From")
        self.to_field = QLineEdit()
        self.to_field.setPlaceholderText("To")
        self.miles_spin = QDoubleSpinBox()
        self.miles_spin.setRange(0, 9999)
        self.miles_spin.setDecimals(1)

        remove_btn = QPushButton("✕")
        remove_btn.setFixedWidth(30)
        remove_btn.clicked.connect(lambda: self.remove_requested.emit(self))

        for w in (QLabel("From:"), self.from_field,
                  QLabel("To:"), self.to_field,
                  QLabel("Miles:"), self.miles_spin,
                  remove_btn):
            layout.addWidget(w)

        self.from_field.textChanged.connect(self.changed)
        self.to_field.textChanged.connect(self.changed)
        self.miles_spin.valueChanged.connect(self.changed)

    def get_leg(self) -> dict:
        return {
            "from_city": self.from_field.text().strip(),
            "to_city": self.to_field.text().strip(),
            "miles": self.miles_spin.value(),
        }


class TravelSection(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._leg_rows: list[_LegRow] = []
        self._rate: float = MILEAGE_RATE
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Mode checkboxes
        self.driving_cb = QCheckBox("Driving")
        self.driving_cb.toggled.connect(self._on_driving_toggled)
        layout.addWidget(self.driving_cb)

        flight_cb = QCheckBox("Flight (coming soon)")
        flight_cb.setEnabled(False)
        bus_cb = QCheckBox("Bus (coming soon)")
        bus_cb.setEnabled(False)
        layout.addWidget(flight_cb)
        layout.addWidget(bus_cb)

        # Driving form (hidden until Driving checked)
        self._driving_form = QWidget()
        form = QVBoxLayout(self._driving_form)

        # Route dropdown
        route_row = QHBoxLayout()
        route_row.addWidget(QLabel("Route:"))
        self.route_combo = QComboBox()
        for r in DEFAULT_ROUTES:
            self.route_combo.addItem(r["label"], r)
        self.route_combo.addItem("Custom", None)
        self.route_combo.currentIndexChanged.connect(self._on_route_changed)
        route_row.addWidget(self.route_combo)
        route_row.addStretch()
        form.addLayout(route_row)

        # Custom single-route fields
        self._custom_widget = QWidget()
        custom_row = QHBoxLayout(self._custom_widget)
        custom_row.setContentsMargins(0, 0, 0, 0)
        self.custom_from = QLineEdit()
        self.custom_from.setPlaceholderText("From")
        self.custom_to = QLineEdit()
        self.custom_to.setPlaceholderText("To")
        self.custom_miles = QDoubleSpinBox()
        self.custom_miles.setRange(0, 9999)
        self.custom_miles.setDecimals(1)
        for w in (QLabel("From:"), self.custom_from,
                  QLabel("To:"), self.custom_to,
                  QLabel("Miles:"), self.custom_miles):
            custom_row.addWidget(w)
        self._custom_widget.setVisible(False)
        self.custom_from.textChanged.connect(self._recalculate)
        self.custom_to.textChanged.connect(self._recalculate)
        self.custom_miles.valueChanged.connect(self._recalculate)
        form.addWidget(self._custom_widget)

        # Trip type
        trip_row = QHBoxLayout()
        self._trip_group = QButtonGroup(self)
        self.roundtrip_radio = QRadioButton("Roundtrip")
        self.roundtrip_radio.setChecked(True)
        self.multicity_radio = QRadioButton("Multi-city")
        self._trip_group.addButton(self.roundtrip_radio)
        self._trip_group.addButton(self.multicity_radio)
        trip_row.addWidget(self.roundtrip_radio)
        trip_row.addWidget(self.multicity_radio)
        trip_row.addStretch()
        form.addLayout(trip_row)
        self.roundtrip_radio.toggled.connect(self._on_trip_type_changed)

        # Multi-city legs
        self._multicity_widget = QWidget()
        self._legs_layout = QVBoxLayout(self._multicity_widget)
        self._legs_layout.setContentsMargins(0, 0, 0, 0)
        add_btn = QPushButton("+ Add Leg")
        add_btn.clicked.connect(self._add_leg)
        self._legs_layout.addWidget(add_btn)
        self._multicity_widget.setVisible(False)
        form.addWidget(self._multicity_widget)

        # Calculated total
        self._total_label = QLabel("Total: 0.0 miles = $0.00")
        form.addWidget(self._total_label)

        self._driving_form.setVisible(False)
        layout.addWidget(self._driving_form)

    def _on_driving_toggled(self, checked: bool):
        self._driving_form.setVisible(checked)
        self._recalculate()

    def _on_route_changed(self, _index: int = 0):
        is_custom = self.route_combo.currentData() is None
        self._custom_widget.setVisible(is_custom)
        self._recalculate()

    def _on_trip_type_changed(self, is_roundtrip: bool):
        self._multicity_widget.setVisible(not is_roundtrip)
        self._recalculate()

    def _add_leg(self):
        leg = _LegRow()
        leg.changed.connect(self._recalculate)
        leg.remove_requested.connect(self._remove_leg)
        self._legs_layout.insertWidget(self._legs_layout.count() - 1, leg)
        self._leg_rows.append(leg)
        self._recalculate()

    def _remove_leg(self, leg: "_LegRow"):
        self._legs_layout.removeWidget(leg)
        leg.deleteLater()
        self._leg_rows.remove(leg)
        self._recalculate()

    def _build_legs(self) -> list[dict]:
        if not self.driving_cb.isChecked():
            return []
        if self.multicity_radio.isChecked():
            return [row.get_leg() for row in self._leg_rows]
        route = self.route_combo.currentData()
        if route is not None:
            return [{"from_city": route["from_city"], "to_city": route["to_city"], "miles": route["miles"]}]
        return [{"from_city": self.custom_from.text().strip(),
                 "to_city": self.custom_to.text().strip(),
                 "miles": self.custom_miles.value()}]

    def _recalculate(self):
        legs = self._build_legs()
        result = calculate_travel(legs, self.roundtrip_radio.isChecked(), self._rate)
        self._total_label.setText(
            f"Total: {result['total_miles']:.1f} miles = ${result['total_amt']:.2f}"
        )
        self.changed.emit()

    def set_mileage_rate(self, rate: float) -> None:
        self._rate = rate
        self._recalculate()

    def get_data(self) -> dict | None:
        if not self.driving_cb.isChecked():
            return None
        legs = self._build_legs()
        roundtrip = self.roundtrip_radio.isChecked()
        calc = calculate_travel(legs, roundtrip, self._rate)
        return {
            "mode": "driving",
            "legs": legs,
            "roundtrip": roundtrip,
            "total_miles": calc["total_miles"],
            "rate": self._rate,
            "total_amt": calc["total_amt"],
        }

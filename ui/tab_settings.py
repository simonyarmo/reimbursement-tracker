from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QDoubleSpinBox, QPushButton, QLabel,
)
from PyQt6.QtCore import pyqtSignal
import constants
import db


class TabSettings(QWidget):
    settings_changed = pyqtSignal(float, dict)  # mileage_rate, meal_rates

    def __init__(self, db_path=None, parent=None):
        super().__init__(parent)
        self._db_path = db_path
        self._setup_ui()
        self._load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.mileage_spin = QDoubleSpinBox()
        self.mileage_spin.setDecimals(4)
        self.mileage_spin.setRange(0.01, 9.9999)
        form.addRow("Mileage Rate ($/mile):", self.mileage_spin)

        self.breakfast_spin = QDoubleSpinBox()
        self.breakfast_spin.setDecimals(2)
        self.breakfast_spin.setRange(0.00, 999.00)
        form.addRow("Breakfast ($):", self.breakfast_spin)

        self.lunch_spin = QDoubleSpinBox()
        self.lunch_spin.setDecimals(2)
        self.lunch_spin.setRange(0.00, 999.00)
        form.addRow("Lunch ($):", self.lunch_spin)

        self.dinner_spin = QDoubleSpinBox()
        self.dinner_spin.setDecimals(2)
        self.dinner_spin.setRange(0.00, 999.00)
        form.addRow("Dinner ($):", self.dinner_spin)

        self.incidentals_spin = QDoubleSpinBox()
        self.incidentals_spin.setDecimals(2)
        self.incidentals_spin.setRange(0.00, 999.00)
        form.addRow("Incidentals ($):", self.incidentals_spin)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        self._save_btn = QPushButton("Save")
        self._save_btn.clicked.connect(self._save)
        self._reset_btn = QPushButton("Reset to Defaults")
        self._reset_btn.clicked.connect(self._reset_to_defaults)
        btn_row.addWidget(self._save_btn)
        btn_row.addWidget(self._reset_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self._status_label = QLabel()
        self._status_label.setVisible(False)
        layout.addWidget(self._status_label)

        layout.addStretch()

    def _load(self):
        s = db.get_settings(self._db_path)
        self.mileage_spin.setValue(s["mileage_rate"])
        self.breakfast_spin.setValue(s["breakfast"])
        self.lunch_spin.setValue(s["lunch"])
        self.dinner_spin.setValue(s["dinner"])
        self.incidentals_spin.setValue(s["incidentals"])

    def _save(self):
        rates = {
            "mileage_rate": self.mileage_spin.value(),
            "breakfast":    self.breakfast_spin.value(),
            "lunch":        self.lunch_spin.value(),
            "dinner":       self.dinner_spin.value(),
            "incidentals":  self.incidentals_spin.value(),
        }
        try:
            db.save_settings(rates, self._db_path)
        except Exception as e:
            self._status_label.setText(f"Error saving settings: {e}")
            self._status_label.setStyleSheet("color: red;")
            self._status_label.setVisible(True)
            return
        self._status_label.setText("Settings saved.")
        self._status_label.setStyleSheet("color: green;")
        self._status_label.setVisible(True)
        meal_rates = {k: rates[k] for k in ("breakfast", "lunch", "dinner", "incidentals")}
        self.settings_changed.emit(rates["mileage_rate"], meal_rates)

    def _reset_to_defaults(self):
        # Restores spinbox values only — does not save to DB or update the New Entry tab.
        # Call Save to persist and propagate the reset values.
        self.mileage_spin.setValue(constants.MILEAGE_RATE)
        self.breakfast_spin.setValue(constants.MEAL_RATES["breakfast"])
        self.lunch_spin.setValue(constants.MEAL_RATES["lunch"])
        self.dinner_spin.setValue(constants.MEAL_RATES["dinner"])
        self.incidentals_spin.setValue(constants.MEAL_RATES["incidentals"])
        self._status_label.setVisible(False)

import calendar
from datetime import date
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QSpinBox, QPushButton, QMessageBox, QButtonGroup, QRadioButton,
)
import db
from export.xlsx_exporter import generate_report


class TabReports(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Period toggle
        toggle_row = QHBoxLayout()
        self._period_group = QButtonGroup(self)
        self.month_radio = QRadioButton("Month")
        self.month_radio.setChecked(True)
        self.year_radio = QRadioButton("Year")
        self._period_group.addButton(self.month_radio)
        self._period_group.addButton(self.year_radio)
        toggle_row.addWidget(QLabel("Report Period:"))
        toggle_row.addWidget(self.month_radio)
        toggle_row.addWidget(self.year_radio)
        toggle_row.addStretch()
        layout.addLayout(toggle_row)

        # Month picker
        self._month_widget = QWidget()
        month_row = QHBoxLayout(self._month_widget)
        month_row.setContentsMargins(0, 0, 0, 0)
        self.month_combo = QComboBox()
        for m in ["January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November", "December"]:
            self.month_combo.addItem(m)
        self.month_combo.setCurrentIndex(date.today().month - 1)
        self.month_year_spin = QSpinBox()
        self.month_year_spin.setRange(2020, 2100)
        self.month_year_spin.setValue(date.today().year)
        month_row.addWidget(self.month_combo)
        month_row.addWidget(self.month_year_spin)
        month_row.addStretch()
        layout.addWidget(self._month_widget)

        # Year picker
        self._year_widget = QWidget()
        year_row = QHBoxLayout(self._year_widget)
        year_row.setContentsMargins(0, 0, 0, 0)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2020, 2100)
        self.year_spin.setValue(date.today().year)
        year_row.addWidget(self.year_spin)
        year_row.addStretch()
        self._year_widget.setVisible(False)
        layout.addWidget(self._year_widget)

        self.month_radio.toggled.connect(self._on_period_toggled)

        gen_btn = QPushButton("Generate Report")
        gen_btn.setFixedHeight(36)
        gen_btn.clicked.connect(self._generate)
        layout.addWidget(gen_btn)

        layout.addStretch()

    def _on_period_toggled(self, month_selected: bool):
        self._month_widget.setVisible(month_selected)
        self._year_widget.setVisible(not month_selected)

    def _generate(self):
        if self.month_radio.isChecked():
            month = self.month_combo.currentIndex() + 1
            year = self.month_year_spin.value()
            _, last_day = calendar.monthrange(year, month)
            start = f"{year:04d}-{month:02d}-01"
            end   = f"{year:04d}-{month:02d}-{last_day:02d}"
            filename = f"Reimbursements_{self.month_combo.currentText()}_{year}.xlsx"
        else:
            year = self.year_spin.value()
            start = f"{year:04d}-01-01"
            end   = f"{year:04d}-12-31"
            filename = f"Reimbursements_{year}.xlsx"

        trips = db.get_trips_for_period(start, end)
        if not trips:
            QMessageBox.information(
                self, "No Data", "No trips found for the selected period."
            )
            return

        output = Path.home() / "Desktop" / filename
        try:
            generate_report(trips, output)
        except OSError as e:
            QMessageBox.critical(self, "Save Failed", f"Could not write report to:\n{output}\n\n{e}")
            return
        QMessageBox.information(self, "Report Generated", f"Saved to:\n{output}")

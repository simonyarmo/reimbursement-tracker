from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QDoubleSpinBox, QCheckBox, QPushButton, QFileDialog,
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import pyqtSignal, Qt


class HotelSection(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._receipt_path: Path | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # No hotel checkbox (day trip opt-out)
        self.no_hotel_cb = QCheckBox("No hotel (day trip)")
        self.no_hotel_cb.toggled.connect(self._on_no_hotel_toggled)
        layout.addWidget(self.no_hotel_cb)

        # Content widget wraps all hotel fields so we can show/hide at once
        self._content_widget = QWidget()
        content_layout = QVBoxLayout(self._content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)

        # Hotel name (optional)
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Hotel Name (optional):"))
        self.name_field = QLineEdit()
        name_row.addWidget(self.name_field)
        content_layout.addLayout(name_row)

        # Total cost
        cost_row = QHBoxLayout()
        cost_row.addWidget(QLabel("Total Cost ($):"))
        self.cost_spin = QDoubleSpinBox()
        self.cost_spin.setRange(0, 99999)
        self.cost_spin.setDecimals(2)
        self.cost_spin.valueChanged.connect(self.changed)
        cost_row.addWidget(self.cost_spin)
        cost_row.addStretch()
        content_layout.addLayout(cost_row)

        # Receipt row
        receipt_row = QHBoxLayout()
        self.receipt_btn = QPushButton("Attach Receipt")
        self.receipt_btn.clicked.connect(self._pick_receipt)
        self.no_receipt_cb = QCheckBox("No receipt available")
        self.no_receipt_cb.toggled.connect(self._on_no_receipt_toggled)
        receipt_row.addWidget(self.receipt_btn)
        receipt_row.addWidget(self.no_receipt_cb)
        receipt_row.addStretch()
        content_layout.addLayout(receipt_row)

        # Thumbnail
        self._thumbnail = QLabel()
        self._thumbnail.setFixedSize(120, 80)
        self._thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._thumbnail.setStyleSheet("border: 1px solid #ccc; background: #f5f5f5;")
        self._thumbnail.setVisible(False)
        content_layout.addWidget(self._thumbnail)

        self._receipt_label = QLabel("No receipt attached")
        self._receipt_label.setStyleSheet("color: gray; font-size: 11px;")
        content_layout.addWidget(self._receipt_label)

        layout.addWidget(self._content_widget)

    def _on_no_hotel_toggled(self, checked: bool):
        self._content_widget.setVisible(not checked)
        self.changed.emit()

    def _pick_receipt(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Receipt", "", "Images (*.png *.jpg *.jpeg *.pdf)"
        )
        if not path:
            return
        self._receipt_path = Path(path)
        self._receipt_label.setText(self._receipt_path.name)
        pixmap = QPixmap(str(self._receipt_path))
        if not pixmap.isNull():
            self._thumbnail.setPixmap(
                pixmap.scaled(120, 80,
                              Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
            )
            self._thumbnail.setVisible(True)
        self.changed.emit()

    def _on_no_receipt_toggled(self, checked: bool):
        self.receipt_btn.setEnabled(not checked)
        if checked:
            self._receipt_path = None
            self._thumbnail.setVisible(False)
            self._receipt_label.setText("Receipt waived")
        else:
            self._receipt_label.setText("No receipt attached")
        self.changed.emit()

    def validate(self) -> str | None:
        if self.no_hotel_cb.isChecked():
            return None
        if self.cost_spin.value() == 0.0:
            return "Hotel total cost is required."
        if not self._receipt_path and not self.no_receipt_cb.isChecked():
            return "Please attach a receipt or check 'No receipt available'."
        return None

    def get_data(self) -> dict | None:
        if self.no_hotel_cb.isChecked():
            return None
        return {
            "hotel_name":   self.name_field.text().strip() or None,
            "total_cost":   self.cost_spin.value(),
            "receipt_path": self._receipt_path,
            "no_receipt":   self.no_receipt_cb.isChecked(),
        }

    def reset(self):
        self.no_hotel_cb.setChecked(False)
        self._content_widget.setVisible(True)
        self.name_field.clear()
        self.cost_spin.setValue(0.0)
        self.no_receipt_cb.setChecked(False)
        self._receipt_path = None
        self._thumbnail.setVisible(False)
        self._receipt_label.setText("No receipt attached")
        self.receipt_btn.setEnabled(True)

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QMessageBox, QHeaderView,
)
from PyQt6.QtCore import Qt
import db
import constants


class TabHistory(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(
            ["Date Range", "Travel $", "Food $", "Hotel $", "Grand Total"]
        )
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            self.tree.header().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        self.tree.setAlternatingRowColors(True)
        layout.addWidget(self.tree)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.delete_btn = QPushButton("Delete Selected Trip")
        self.delete_btn.setEnabled(False)
        self.delete_btn.clicked.connect(self._delete_selected)
        btn_row.addWidget(self.delete_btn)
        layout.addLayout(btn_row)

        self.tree.itemSelectionChanged.connect(self._on_selection_changed)

    def refresh(self):
        self.tree.clear()
        self.delete_btn.setEnabled(False)

        for trip in db.get_all_trips():
            item = QTreeWidgetItem([
                f"{trip['start_date']} – {trip['end_date']}",
                f"${trip['travel_total']:.2f}",
                f"${trip['food_total']:.2f}",
                f"${trip['hotel_total']:.2f}",
                f"${trip['grand_total']:.2f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, trip["id"])

            detail = db.get_trip_detail(trip["id"])

            if detail.get("travel"):
                t = detail["travel"]
                legs_str = " + ".join(
                    f"{l['from_city']}→{l['to_city']} ({l['miles']}mi)"
                    for l in t["legs"]
                )
                rt = " (roundtrip)" if t["roundtrip"] else ""
                child = QTreeWidgetItem([
                    "", f"Driving{rt}: {legs_str} — "
                        f"{t['total_miles']:.1f}mi × ${t['rate']:.2f} = ${t['total_amt']:.2f}",
                    "", "", "",
                ])
                item.addChild(child)

            for food in detail.get("food", []):
                meals = [
                    name for name, checked in [
                        ("Breakfast", food["breakfast"]),
                        ("Lunch", food["lunch"]),
                        ("Dinner", food["dinner"]),
                        ("Incidentals", food["incidentals"]),
                    ] if checked
                ]
                child = QTreeWidgetItem([
                    "", "",
                    f"{food['entry_date']}: {', '.join(meals)} = ${food['day_total']:.2f}",
                    "", "",
                ])
                item.addChild(child)

            if detail.get("hotel"):
                h = detail["hotel"]
                name = h["hotel_name"] or "Hotel"
                receipt = (h["receipt_file"] or ("waived" if h["no_receipt"] else "missing"))
                child = QTreeWidgetItem([
                    "", "", "",
                    f"{name} — ${h['total_cost']:.2f} (receipt: {receipt})",
                    "",
                ])
                item.addChild(child)

            self.tree.addTopLevelItem(item)

    def _on_selection_changed(self):
        selected = self.tree.selectedItems()
        is_top = bool(selected) and selected[0].parent() is None
        self.delete_btn.setEnabled(is_top)

    def _delete_selected(self):
        selected = self.tree.selectedItems()
        if not selected or selected[0].parent() is not None:
            return
        item = selected[0]
        trip_id = item.data(0, Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(
            self, "Delete Trip",
            f"Delete trip {item.text(0)}? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            detail = db.get_trip_detail(trip_id)
            if detail.get("hotel") and detail["hotel"].get("receipt_file"):
                receipt_path = constants.RECEIPTS_DIR / detail["hotel"]["receipt_file"]
                try:
                    receipt_path.unlink(missing_ok=True)
                except OSError:
                    pass
            db.delete_trip(trip_id)
            self.refresh()

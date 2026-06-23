from PyQt6.QtWidgets import QMainWindow, QTabWidget
import db
from ui.tab_new_entry import TabNewEntry
from ui.tab_history import TabHistory
from ui.tab_reports import TabReports
from ui.tab_settings import TabSettings


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new      = TabNewEntry()
        self.tab_history  = TabHistory()
        self.tab_reports  = TabReports()
        self.tab_settings = TabSettings()

        self.tabs.addTab(self.tab_new,      "New Entry")
        self.tabs.addTab(self.tab_history,  "History")
        self.tabs.addTab(self.tab_reports,  "Reports")
        self.tabs.addTab(self.tab_settings, "Settings")

        self.tab_new.trip_saved.connect(self.tab_history.refresh)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tab_settings.settings_changed.connect(self.tab_new.refresh_rates)

        s = db.get_settings()
        meal_rates = {k: s[k] for k in ("breakfast", "lunch", "dinner", "incidentals")}
        self.tab_new.refresh_rates(s["mileage_rate"], meal_rates)

    def _on_tab_changed(self, index: int):
        if self.tabs.widget(index) is self.tab_history:
            self.tab_history.refresh()

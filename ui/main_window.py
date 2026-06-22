from PyQt6.QtWidgets import QMainWindow, QTabWidget, QLabel
from ui.tab_new_entry import TabNewEntry
from ui.tab_history import TabHistory


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new = TabNewEntry()
        self.tab_history = TabHistory()

        self.tabs.addTab(self.tab_new, "New Entry")
        self.tabs.addTab(self.tab_history, "History")
        self.tabs.addTab(QLabel("Reports — coming soon"), "Reports")

        self.tab_new.trip_saved.connect(self.tab_history.refresh)
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _on_tab_changed(self, index: int):
        if self.tabs.widget(index) is self.tab_history:
            self.tab_history.refresh()

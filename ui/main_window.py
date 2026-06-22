from PyQt6.QtWidgets import QMainWindow, QTabWidget, QLabel
from ui.tab_new_entry import TabNewEntry


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_new = TabNewEntry()
        self.tabs.addTab(self.tab_new, "New Entry")
        self.tabs.addTab(QLabel("History — coming soon"), "History")
        self.tabs.addTab(QLabel("Reports — coming soon"), "Reports")

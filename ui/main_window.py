from PyQt6.QtWidgets import QMainWindow, QTabWidget, QLabel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reimbursement Tracker")
        self.setMinimumSize(900, 700)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tabs.addTab(QLabel("New Entry — coming soon"), "New Entry")
        self.tabs.addTab(QLabel("History — coming soon"), "History")
        self.tabs.addTab(QLabel("Reports — coming soon"), "Reports")

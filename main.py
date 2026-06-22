import sys
from PyQt6.QtWidgets import QApplication
from constants import DATA_DIR, RECEIPTS_DIR
import db
from ui.main_window import MainWindow


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    db.init_db()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

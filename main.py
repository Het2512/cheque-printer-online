import sqlite3
import sys
from frontend.theme import STYLESHEET, DARK
from PyQt6.QtWidgets import QApplication, QMessageBox

from backend.settings_service import get_settings
from database.db import init_db
from database.seed import seed_database, write_sample_csv
from frontend.main_window import MainWindow
from frontend.settings_page import apply_settings


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    try:
        init_db()
        write_sample_csv()
        apply_settings(get_settings())
    except (OSError, sqlite3.Error) as error:
        QMessageBox.critical(None, "ChequeFlow",
                             f"Could not open the database:\n{error}")
        return 1
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

app = QApplication(sys.argv)
app.setStyleSheet(STYLESHEET)
app.setStyleSheet(DARK)
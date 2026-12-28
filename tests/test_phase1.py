import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from database.db import connect, init_db
from frontend.main_window import MainWindow

app = QApplication.instance() or QApplication([])


class Phase1Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        init_db(self.db)
        init_db(self.db)  # safe to run twice

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_tables_exist(self):
        with connect(self.db) as c:
            names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"users", "payments", "batches", "batch_items", "simulation_jobs",
                         "activity_logs", "application_settings"} <= names)

    def test_duplicate_reference_rejected(self):
        sql = ("INSERT INTO payments (reference, payee_name, amount_paise, payment_date) "
               "VALUES (?, 'Test', 100, '2026-12-28')")
        with connect(self.db) as c:
            c.execute(sql, ("PAY-1",))
        with self.assertRaises(sqlite3.IntegrityError), connect(self.db) as c:
            c.execute(sql, ("pay-1",))

    def test_navigation(self):
        window = MainWindow()
        for i in range(8):
            window.buttons.button(i).click()
            self.assertEqual(window.pages.currentIndex(), i)


if __name__ == "__main__":
    unittest.main()

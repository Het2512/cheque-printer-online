"""Small helpers shared by the table screens."""
from datetime import date

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHeaderView, QMessageBox, QPushButton,
                             QTableWidget, QTableWidgetItem)

from backend.dashboard_service import format_inr

PAYMENT_HEADERS = ["Reference", "Payee", "Amount", "Date", "Status"]


class Item(QTableWidgetItem):
    """Shows formatted text but sorts by the raw value."""
    def __init__(self, text, key):
        super().__init__(text)
        self.key = key

    def __lt__(self, other):
        return self.key < other.key


def show_date(iso):
    return date.fromisoformat(iso).strftime(DATE_FORMAT)


def payment_cells(p):
    return [(p["reference"], p["reference"]), (p["payee_name"], p["payee_name"].lower()),
            (format_inr(p["amount_paise"]), p["amount_paise"]),
            (show_date(p["payment_date"]), p["payment_date"]), (p["status"], p["status"])]


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().hide()
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setSortingEnabled(True)
    return table


def fill(table, rows):
    """rows: list of (id, [(text, sort_key), ...])."""
    table.setSortingEnabled(False)
    table.clearContents()
    table.setRowCount(len(rows))
    for r, (row_id, cells) in enumerate(rows):
        for col, (text, key) in enumerate(cells):
            item = Item(text, key)
            item.setData(Qt.ItemDataRole.UserRole, row_id)
            table.setItem(r, col, item)
    table.setSortingEnabled(True)


def selected_ids(table):
    return [table.item(i.row(), 0).data(Qt.ItemDataRole.UserRole)
            for i in table.selectionModel().selectedRows()]


def safely(parent, action):
    try:
        action()
    except Exception as error:
        QMessageBox.warning(parent, "ChequeFlow", str(error))


def button(parent, layout, text, slot):
    b = QPushButton(text)
    b.clicked.connect(lambda: safely(parent, slot))
    layout.addWidget(b)
    return b


def confirm(parent, question):
    return QMessageBox.question(parent, "Please confirm", question) == QMessageBox.StandardButton.Yes

DATE_FORMAT = "%d-%m-%Y"  # changed from Settings

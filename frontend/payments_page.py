from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                             QVBoxLayout, QWidget)

from backend import payment_service as service
from backend.validation import FIELDS, parse_date

from .widgets import (PAYMENT_HEADERS, button, confirm, fill, make_table,
                      payment_cells, safely, selected_ids, show_date)


class PaymentDialog(QDialog):
    def __init__(self, parent, payment=None):
        super().__init__(parent)
        self.setWindowTitle("Edit payment" if payment else "Add payment")
        self.setMinimumWidth(380)
        self.payment_id = payment["id"] if payment else None
        start = {} if not payment else {
            "reference": payment["reference"], "payee": payment["payee_name"],
            "amount": f"{payment['amount_paise'] / 100:.2f}",
            "date": show_date(payment["payment_date"]), "description": payment["description"]}
        form = QFormLayout(self)
        self.inputs = {k: QLineEdit(start.get(k, "")) for k in FIELDS}
        self.inputs["date"].setPlaceholderText("DD-MM-YYYY")
        for key, label in FIELDS.items():
            form.addRow(label, self.inputs[key])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(lambda: safely(self, self.save))
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def save(self):
        service.save_payment({k: w.text() for k, w in self.inputs.items()}, self.payment_id)
        self.accept()


class PaymentsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("Payments", objectName="title"))

        filters = QHBoxLayout()
        self.search = QLineEdit(placeholderText="Search payee or reference")
        self.start = QLineEdit(placeholderText="From DD-MM-YYYY")
        self.end = QLineEdit(placeholderText="To DD-MM-YYYY")
        self.status = QComboBox()
        self.status.addItems(["All statuses", "pending", "batched", "simulated",
                              "failed", "uncertain"])
        for widget in (self.search, self.start, self.end, self.status):
            filters.addWidget(widget)
        self.search.textChanged.connect(self.refresh)
        self.start.editingFinished.connect(self.refresh)
        self.end.editingFinished.connect(self.refresh)
        self.status.currentIndexChanged.connect(self.refresh)
        layout.addLayout(filters)

        self.table = make_table(PAYMENT_HEADERS)
        self.table.cellDoubleClicked.connect(lambda *_: safely(self, self.details))
        layout.addWidget(self.table, 1)
        self.count = QLabel(objectName="subtitle")
        layout.addWidget(self.count)

        actions = QHBoxLayout()
        actions.addStretch()
        for text, slot in (("Add payment", self.add), ("View details", self.details),
                           ("Edit", self.edit), ("Delete", self.delete)):
            button(self, actions, text, slot)
        layout.addLayout(actions)

    def refresh(self, *_):
        dates, invalid = [], False
        for box in (self.start, self.end):
            dates.append(parse_date(box.text()))
            invalid |= bool(box.text().strip()) and dates[-1] is None
        status = self.status.currentText() if self.status.currentIndex() else ""
        data = service.list_payments(self.search.text().strip(), status, *dates)
        self.rows = {p["id"]: p for p in data}
        fill(self.table, [(p["id"], payment_cells(p)) for p in data])
        self.count.setText("Invalid date filter ignored. Use DD-MM-YYYY." if invalid
                           else f"{len(data)} records")

    def current(self):
        ids = selected_ids(self.table)
        if len(ids) != 1:
            raise ValueError("Select one payment.")
        return self.rows[ids[0]]

    def add(self):
        if PaymentDialog(self).exec():
            self.refresh()

    def edit(self):
        payment = self.current()
        if payment["status"] != "pending":
            raise ValueError("Only pending payments can be edited.")
        if PaymentDialog(self, payment).exec():
            self.refresh()

    def delete(self):
        payment = self.current()
        if confirm(self, f"Delete {payment['reference']}?"):
            service.delete_payment(payment["id"])
            self.refresh()

    def details(self):
        p = self.current()
        text = "\n".join(f"{h}: {c[0]}" for h, c in zip(PAYMENT_HEADERS, payment_cells(p)))
        QMessageBox.information(self, "Payment details",
                                f"{text}\nDescription: {p['description']}")
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                             QVBoxLayout, QWidget)

from backend import batch_service as service
from backend.dashboard_service import format_inr
from backend.payment_service import list_payments

from .widgets import (PAYMENT_HEADERS, button, confirm, fill, make_table,
                      payment_cells, selected_ids, show_date)


class BatchesPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("Batch Management", objectName="title"))
        self.batches = make_table(["Batch ID", "Status", "Records", "Total", "Created"])
        self.batches.itemSelectionChanged.connect(self.show_items)
        layout.addWidget(self.batches, 1)
        layout.addWidget(QLabel("Payments in selected batch", objectName="heading"))
        self.items = make_table(PAYMENT_HEADERS)
        layout.addWidget(self.items, 1)
        actions = QHBoxLayout()
        actions.addStretch()
        for text, slot in (("New batch", self.new), ("Add payments", self.add),
                           ("Move to next status", self.advance), ("Delete draft", self.delete)):
            button(self, actions, text, slot)
        layout.addLayout(actions)

    def refresh(self):
        fill(self.batches, [(b["id"], [
            (b["batch_code"], b["batch_code"]), (b["status"], b["status"]),
            (str(b["records"]), b["records"]), (format_inr(b["total"]), b["total"]),
            (show_date(b["created"]), b["created"])]) for b in service.list_batches()])
        self.show_items()

    def show_items(self):
        ids = selected_ids(self.batches)
        rows = service.batch_payments(ids[0]) if ids else []
        fill(self.items, [(p["id"], payment_cells(p)) for p in rows])

    def pick(self):
        """Let the person choose pending payments. Returns their ids."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Select pending payments (Ctrl or Shift for several)")
        dialog.resize(760, 480)
        layout = QVBoxLayout(dialog)
        table = make_table(PAYMENT_HEADERS)
        fill(table, [(p["id"], payment_cells(p)) for p in list_payments(status="pending")])
        layout.addWidget(table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        return selected_ids(table) if dialog.exec() else []

    def current(self):
        ids = selected_ids(self.batches)
        if not ids:
            raise ValueError("Select a batch first.")
        return ids[0]

    def new(self):
        ids = self.pick()
        if ids:
            service.create_batch(ids)
            self.refresh()

    def add(self):
        batch_id = self.current()
        ids = self.pick()
        if ids:
            service.add_to_batch(batch_id, ids)
            self.refresh()

    def advance(self):
        batch_id = self.current()
        if confirm(self, "Move this batch to the next status?"):
            service.advance(batch_id)
            self.refresh()

    def delete(self):
        batch_id = self.current()
        if confirm(self, "Delete this draft? Its payments return to pending."):
            service.delete_draft(batch_id)
            self.refresh()
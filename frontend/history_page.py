from PyQt6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QVBoxLayout, QWidget)

from backend import batch_service
from backend import report_service as service
from backend.dashboard_service import format_inr

from .widgets import button, fill, make_table, show_date


class HistoryPage(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("History & Reports", objectName="title"))
        filters = QHBoxLayout()
        self.search = QLineEdit(placeholderText="Search batch, reference or payee")
        self.status = QComboBox()
        self.status.addItems(["All statuses", "success", "failed", "uncertain"])
        self.search.textChanged.connect(self.refresh)
        self.status.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.status)
        layout.addLayout(filters)
        self.table = make_table(service.HEADERS)
        layout.addWidget(self.table, 1)
        actions = QHBoxLayout()
        actions.addStretch()
        button(self, actions, "Batch summaries", self.summaries)
        for kind in ("xlsx", "csv", "pdf"):
            button(self, actions, f"Export {kind.upper()}", lambda k=kind: self.export(k))
        layout.addLayout(actions)

    def refresh(self, *_):
        status = self.status.currentText() if self.status.currentIndex() else ""
        self.rows = service.history_rows(self.search.text().strip(), status)
        fill(self.table, [(i, [(r[0], r[0]), (r[1], r[1]), (r[2], r[2]),
                               (format_inr(round(r[3] * 100)), r[3]),
                               (show_date(r[4]), r[4]), (r[5], r[5])])
                          for i, r in enumerate(self.rows)])

    def summaries(self):
        lines = [f"{b['batch_code']}: {b['records']} records, {format_inr(b['total'])}, "
                 f"{b['status']}" for b in batch_service.list_batches()]
        box = QMessageBox(QMessageBox.Icon.Information, "Batch summaries",
                          f"{len(lines)} batches", parent=self)
        box.setDetailedText("\n".join(lines) or "No batches yet.")
        box.exec()

    def export(self, kind):
        path, _ = QFileDialog.getSaveFileName(self, "Export history", f"history.{kind}",
                                              f"{kind.upper()} (*.{kind})")
        if path:
            service.export(self.rows, path)
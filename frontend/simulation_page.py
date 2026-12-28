from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel,
                             QProgressBar, QVBoxLayout, QWidget)

from backend import batch_service
from backend import simulation_service as service
from backend.dashboard_service import format_inr

from .widgets import button, confirm, fill, make_table, payment_cells, PAYMENT_HEADERS, safely


class SimulationPage(QWidget):
    def __init__(self):
        super().__init__()
        self.queue, self.total = [], 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("Simulation", objectName="title"))
        top = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.currentIndexChanged.connect(self.show_records)
        top.addWidget(self.combo, 1)
        self.demo = QCheckBox("Include demo failures")
        top.addWidget(self.demo)
        self.run_button = button(self, top, "Start simulation", self.start)
        self.report_button = button(self, top, "Save PDF report", self.report)
        layout.addLayout(top)

        layout.addWidget(QLabel("Records in this batch", objectName="heading"))
        self.records = make_table(PAYMENT_HEADERS)
        layout.addWidget(self.records, 1)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.summary = QLabel(objectName="subtitle")
        layout.addWidget(self.summary)
        layout.addWidget(QLabel("Simulation history", objectName="heading"))
        self.log = make_table(["Batch ID", "Reference", "Payee", "Amount", "Result", "Note"])
        layout.addWidget(self.log, 1)

        self.timer = QTimer(self, interval=250)
        self.timer.timeout.connect(lambda: safely(self, self.step))

    def refresh(self):
        if self.queue:  # leave a running simulation alone
            return
        service.recover_interrupted()
        selected = self.combo.currentData()
        self.combo.blockSignals(True)
        self.combo.clear()
        for b in batch_service.list_batches():
            self.combo.addItem(f"{b['batch_code']} ({b['status']})", b["id"])
        self.combo.setCurrentIndex(max(0, self.combo.findData(selected)))
        self.combo.blockSignals(False)
        self.show_records()
        self.show_history()

    def show_records(self, *_):
        batch_id = self.combo.currentData()
        rows = batch_service.batch_payments(batch_id) if batch_id else []
        fill(self.records, [(p["id"], payment_cells(p)) for p in rows])
        ready = "(Approved for Simulation)" in self.combo.currentText()
        self.run_button.setEnabled(True)
        self.summary.setText("Ready to simulate." if ready else
                             "To start, pick a batch marked Approved for Simulation "
                             "(Batch Management, then Move to next status twice).")

    def show_history(self):
        rows = []
        for j in service.history():
            cells = [(j[k], j[k]) for k in ("batch_code", "reference", "payee_name")]
            cells.append((format_inr(j["amount_paise"]), j["amount_paise"]))
            cells += [(j[k], j[k]) for k in ("status", "message")]
            rows.append((j["id"], cells))
        fill(self.log, rows)

    def busy(self, running):
        for widget in (self.combo, self.demo, self.run_button, self.report_button):
            widget.setEnabled(not running)

    def start(self):
        if "(Approved for Simulation)" not in self.combo.currentText():
            raise ValueError("This batch is not ready. In Batch Management, move a Draft "
                             "batch to the next status twice.")
        count = self.records.rowCount()
        if not confirm(self, f"Simulate {count} records? Nothing will actually be printed."):
            return
        self.queue = service.start_run(self.combo.currentData())
        self.total = len(self.queue)
        self.progress.setRange(0, self.total)
        self.progress.setValue(0)
        self.busy(True)
        self.timer.start()

    def step(self):
        try:
            if self.queue:
                position = self.total - len(self.queue) + 1
                service.process_job(self.queue[0], position, self.demo.isChecked())
                self.queue.pop(0)
                self.progress.setValue(position)
            if not self.queue:
                self.finish()
        except Exception:
            self.queue = []  # leftovers become uncertain on the next refresh
            self.finish()
            raise

    def finish(self):
        self.timer.stop()
        batch_id = self.combo.currentData()
        self.busy(False)
        self.refresh()
        results = [j["status"] for j in service.history(batch_id)]
        self.summary.setText(", ".join(f"{results.count(s)} {s}"
                                       for s in ("success", "failed", "uncertain")))

    def report(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save report", "simulation_report.pdf",
                                              "PDF (*.pdf)")
        if path:
            service.export_report(self.combo.currentData(), path)
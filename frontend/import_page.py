from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QGridLayout,
                             QHBoxLayout, QHeaderView, QLabel, QMessageBox,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from backend import excel_import as service
from backend.validation import FIELDS, validate


class ImportPage(QWidget):
    def __init__(self):
        super().__init__()
        self.frame, self.results = None, []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(12)
        layout.addWidget(QLabel("Import Payments", objectName="title"))

        bar = QHBoxLayout()
        self.button(bar, "Choose Excel or CSV file", self.choose)
        self.button(bar, "Save sample template", self.template)
        bar.addStretch()
        layout.addLayout(bar)

        mapping = QGridLayout()
        self.combos = {}
        for col, (key, label) in enumerate(FIELDS.items()):
            combo = QComboBox()
            combo.activated.connect(self.check)
            mapping.addWidget(QLabel(label), 0, col)
            mapping.addWidget(combo, 1, col)
            self.combos[key] = combo
        layout.addLayout(mapping)

        self.summary = QLabel("Choose a file to begin.", objectName="subtitle")
        layout.addWidget(self.summary)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["Row", *FIELDS.values(), "Errors"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        self.export_button = self.button(actions, "Export errors", self.export)
        self.import_button = self.button(actions, "Import valid rows", self.save)
        layout.addLayout(actions)
        self.export_button.setEnabled(False)
        self.import_button.setEnabled(False)

    def button(self, layout, text, slot):
        button = QPushButton(text)
        button.clicked.connect(lambda: self.safely(slot))
        layout.addWidget(button)
        return button

    def safely(self, action):
        try:
            action()
        except Exception as error:  # show file and database problems to the user
            QMessageBox.critical(self, "ChequeFlow", str(error))

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open payments", "",
                                              "Payments (*.xlsx *.csv)")
        if path:
            self.load(path)

    def load(self, path):
        self.frame = service.read_file(path)
        guess = service.auto_map(self.frame.columns)
        for key, combo in self.combos.items():
            combo.clear()
            combo.addItems(["(not mapped)", *map(str, self.frame.columns)])
            if guess[key] is not None:
                combo.setCurrentText(str(guess[key]))
        self.check()

    def check(self):
        if self.frame is None:
            return
        rows = [{k: record[c.currentIndex() - 1] if c.currentIndex() else ""
                 for k, c in self.combos.items()}
                for record in self.frame.itertuples(index=False, name=None)]
        # keep true file row numbers, then drop blank rows
        self.results = [r for r, raw in zip(validate(rows, service.existing_references()),
                        self.frame.itertuples(index=False)) if any(str(v).strip() for v in raw)]
        self.table.setRowCount(len(self.results))
        for i, r in enumerate(self.results):
            values = [str(r["row"]), *(r[k] for k in FIELDS), "; ".join(r["errors"])]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if r["errors"]:
                    item.setForeground(QColor("#7F1D1D"))
                self.table.setItem(i, col, item)
        bad = sum(bool(r["errors"]) for r in self.results)
        good = len(self.results) - bad
        self.summary.setText(f"{good} valid, {bad} invalid")
        self.export_button.setEnabled(bad > 0)
        self.import_button.setEnabled(good > 0)

    def save(self):
        count = service.save_valid(self.results)
        self.import_button.setEnabled(False)
        self.summary.setText(f"Imported {count} records. Invalid rows were not saved.")

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export errors", "errors.xlsx",
                                              "Excel (*.xlsx);;CSV (*.csv)")
        if path:
            service.export_errors(self.results, path)

    def template(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save template",
                                              "payment_template.xlsx", "Excel (*.xlsx)")
        if path:
            service.save_template(path)
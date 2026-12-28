from PyQt6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout,
                             QWidget)

from backend import settings_service as service

from . import widgets
from .theme import DARK, STYLESHEET
from .widgets import button, confirm

FORMATS = {"DD-MM-YYYY": "%d-%m-%Y", "DD/MM/YYYY": "%d/%m/%Y", "YYYY-MM-DD": "%Y-%m-%d"}


def apply_settings(values):
    widgets.DATE_FORMAT = FORMATS.get(values.get("date_format"), "%d-%m-%Y")
    dark = values.get("theme") == "dark"
    QApplication.instance().setStyleSheet(STYLESHEET + (DARK if dark else ""))


class SettingsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("Settings", objectName="title"))
        form = QFormLayout()
        self.name = QLineEdit()
        self.date_format = QComboBox()
        self.date_format.addItems(FORMATS)
        self.theme = QComboBox()
        self.theme.addItems(["light", "dark"])
        form.addRow("Profile name", self.name)
        form.addRow("Currency", QLabel("INR (₹)"))
        form.addRow("Date format", self.date_format)
        form.addRow("Theme", self.theme)
        layout.addLayout(form)
        actions = QHBoxLayout()
        for text, slot in (("Save settings", self.save), ("Back up database", self.backup),
                           ("Reset sample data", self.reset)):
            button(self, actions, text, slot)
        actions.addStretch()
        layout.addLayout(actions)
        layout.addStretch()

    def refresh(self):
        values = service.get_settings()
        self.name.setText(values.get("profile_name", ""))
        self.date_format.setCurrentText(values.get("date_format", "DD-MM-YYYY"))
        self.theme.setCurrentText(values.get("theme", "light"))

    def save(self):
        values = {"profile_name": self.name.text().strip(),
                  "date_format": self.date_format.currentText(),
                  "theme": self.theme.currentText()}
        service.save_settings(values)
        apply_settings(values)
        QMessageBox.information(self, "ChequeFlow", "Settings saved.")

    def backup(self):
        path, _ = QFileDialog.getSaveFileName(self, "Back up database",
                                              "chequeflow_backup.db", "Database (*.db)")
        if path:
            service.backup(path)
            QMessageBox.information(self, "ChequeFlow", "Backup saved.")

    def reset(self):
        if confirm(self, "Delete all payments, batches and history, then reload sample data?"):
            service.reset_sample_data()
            QMessageBox.information(self, "ChequeFlow", "Sample data restored.")
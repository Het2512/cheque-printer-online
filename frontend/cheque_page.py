"""Print details onto your own pre-printed cheque leaf (202 x 92 mm)."""
from datetime import date

from PyQt6.QtCore import QMarginsF, QPointF, QRectF, QSizeF, Qt
from PyQt6.QtGui import (QColor, QFont, QFontMetricsF, QPageLayout, QPageSize,
                         QPainter, QPen)
from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget)

from backend.amount_converter import amount_in_words
from backend.dashboard_service import format_inr
from backend.payment_service import list_payments, log
from backend.settings_service import get_settings, save_settings
from backend.validation import parse_amount, parse_date
from database.db import connect

from .widgets import button, confirm, show_date

W, H = 202, 92  # cheque size in mm


def draw_cheque(g, k, data, dx=0, dy=0):
    """Draw only the printed details. k = device pixels per mm; dx, dy in mm."""
    def font(mm, bold=False):
        f = QFont("Arial")
        f.setPixelSize(max(1, round(mm * k)))
        f.setBold(bold)
        g.setFont(f)
        return QFontMetricsF(f, g.device())

    def text(x, y, value):
        g.drawText(QPointF(x * k, y * k), value)

    def fitted(x, y, width, value, mm=4.2):
        while font(mm).horizontalAdvance(value) > width * k and mm > 2:
            mm -= 0.2
        text(x, y, value)

    g.save()
    g.translate(dx * k, dy * k)
    g.setPen(QPen(QColor("black"), 0.35 * k))
    if data["crossed"]:
        g.drawLine(QPointF(0, 18 * k), QPointF(24 * k, 0))
        g.drawLine(QPointF(0, 27 * k), QPointF(36 * k, 0))
        g.save()
        g.translate(15 * k, 11.3 * k)
        g.rotate(-36.9)
        font(2.7, True)
        g.drawText(QRectF(-18 * k, -3 * k, 36 * k, 6 * k),
                   Qt.AlignmentFlag.AlignCenter, "A/C PAYEE ONLY")
        g.restore()
    if data["date"]:  # one digit in each DDMMYYYY box
        font(4.2)
        for i, digit in enumerate(data["date"]):
            text(148 + i * 6.4, 10, digit)
    fitted(24, 22, 150, data["name"])
    if data["paise"]:
        words = amount_in_words(data["paise"]).removeprefix("Rupees ").split()
        mm = 4.0
        while True:  # wrap onto two lines, shrinking the font if needed
            metrics, lines = font(mm), [""]
            for word in words:
                trial = f"{lines[-1]} {word}".strip()
                if metrics.horizontalAdvance(trial) > 118 * k and lines[-1]:
                    lines.append(word)
                else:
                    lines[-1] = trial
            if len(lines) <= 2 or mm <= 2:
                break
            mm -= 0.2
        for line, y in zip(lines, (31.5, 40)):
            text(31, y, line)
        fitted(163, 39.5, 34, f"**{format_inr(data['paise'])[1:]}/-")
    g.restore()


class Preview(QWidget):
    data, offset = None, (0, 0)

    def paintEvent(self, _event):
        g = QPainter(self)
        k = min(self.width() / W, self.height() / H)
        g.fillRect(QRectF(0, 0, W * k, H * k), QColor("white"))
        if self.data:
            draw_cheque(g, k, self.data, *self.offset)


class ChequePage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("Print Cheque", objectName="title"))
        form = QFormLayout()
        self.records = QComboBox()
        self.records.activated.connect(self.use_record)
        self.name = QLineEdit()
        self.amount = QLineEdit(placeholderText="Example: 12500.00")
        self.date = QLineEdit(placeholderText="DD-MM-YYYY")
        self.crossed = QCheckBox("A/C Payee crossing")
        self.crossed.setChecked(True)
        self.dx, self.dy = QDoubleSpinBox(), QDoubleSpinBox()
        for box in (self.dx, self.dy):
            box.setRange(-100, 200)
            box.setSingleStep(0.5)
            box.setSuffix(" mm")
            box.valueChanged.connect(self.update_preview)
        for label, widget in (("Fill from saved payment", self.records), ("Payee name", self.name),
                              ("Amount", self.amount), ("Date", self.date), ("", self.crossed),
                              ("Move right (+) / left (-)", self.dx),
                              ("Move down (+) / up (-)", self.dy)):
            form.addRow(label, widget)
        for edit in (self.name, self.amount, self.date):
            edit.textChanged.connect(self.update_preview)
        self.crossed.toggled.connect(self.update_preview)
        layout.addLayout(form)
        self.preview = Preview()
        self.preview.setMinimumHeight(230)
        layout.addWidget(self.preview, 1)
        actions = QHBoxLayout()
        actions.addStretch()
        button(self, actions, "Test print on plain paper", lambda: self.print_cheque(True))
        button(self, actions, "Print on cheque", lambda: self.print_cheque(False))
        layout.addLayout(actions)
        self.date.setText(date.today().strftime("%d-%m-%Y"))

    def refresh(self):
        values = get_settings()
        self.dx.setValue(float(values.get("cheque_dx", 0)))
        self.dy.setValue(float(values.get("cheque_dy", 0)))
        self.records.clear()
        self.records.addItem("(type manually)", None)
        for p in list_payments():
            self.records.addItem(f"{p['reference']} - {p['payee_name']}", p)

    def use_record(self):
        p = self.records.currentData()
        if p:
            self.name.setText(p["payee_name"])
            self.amount.setText(f"{p['amount_paise'] / 100:.2f}")
            self.date.setText(show_date(p["payment_date"]))

    def values(self):
        iso = parse_date(self.date.text())
        return {"name": self.name.text().strip(), "paise": parse_amount(self.amount.text()),
                "date": date.fromisoformat(iso).strftime("%d%m%Y") if iso else "",
                "crossed": self.crossed.isChecked()}

    def update_preview(self, *_):
        self.preview.data, self.preview.offset = self.values(), (self.dx.value(), self.dy.value())
        self.preview.update()

    def print_cheque(self, test):
        data = self.values()
        if not (data["name"] and data["paise"] and data["date"]):
            raise ValueError("Enter a payee name, a valid amount and a date (DD-MM-YYYY).")
        key = f"{data['name']} | {format_inr(data['paise'])} | {data['date']}"
        if not test:
            with connect() as c:
                before = c.execute("SELECT 1 FROM activity_logs WHERE action='Cheque sent to "
                                   "printer' AND details=?", (key,)).fetchone()
            warning = "\n\nThis was ALREADY sent to the printer once." if before else ""
            if not confirm(self, f"Print this cheque?\n{key}{warning}"):
                return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageLayout(QPageLayout(
            QPageSize(QSizeF(H, W), QPageSize.Unit.Millimeter),
            QPageLayout.Orientation.Landscape, QMarginsF(0, 0, 0, 0)))
        printer.setFullPage(True)
        if not QPrintDialog(printer, self).exec():
            return
        save_settings({"cheque_dx": str(self.dx.value()), "cheque_dy": str(self.dy.value())})
        g = QPainter()
        if not g.begin(printer):
            raise ValueError("Could not start the printer.")
        k = printer.resolution() / 25.4
        if test:  # outline to compare against a real cheque
            g.drawRect(QRectF(0, 0, W * k, H * k))
        draw_cheque(g, k, data, self.dx.value(), self.dy.value())
        g.end()
        if not test:
            with connect() as c:
                log(c, "Cheque sent to printer", key)
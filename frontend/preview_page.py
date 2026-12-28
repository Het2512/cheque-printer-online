import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from backend import batch_service
from backend.amount_converter import amount_in_words
from backend.dashboard_service import format_inr

from .widgets import button, show_date

MARK = "SIMULATION ONLY — NOT A VALID CHEQUE"


class Sheet(QWidget):
    """A fictional payment sheet. Deliberately unlike a bank cheque."""
    payment = None

    def paintEvent(self, _event):
        g = QPainter(self)
        g.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = min(self.width() - 20, 760)
        h = w * 0.62
        g.translate((self.width() - w) / 2, 10)
        g.setPen(QPen(QColor("#0F2A4A"), 2, Qt.PenStyle.DashLine))
        g.setBrush(QColor("white"))
        g.drawRoundedRect(QRectF(0, 0, w, h), 14, 14)
        p = self.payment
        if not p:
            g.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter,
                       "No payments to preview. Create a batch first.")
            return
        lines = [("Payment simulation sheet", ""), ("Reference", p["reference"]),
                 ("Date", show_date(p["payment_date"])), ("Payee", p["payee_name"]),
                 ("Amount", format_inr(p["amount_paise"])),
                 ("In words", amount_in_words(p["amount_paise"]))]
        for i, (label, value) in enumerate(lines):
            text = f"{label}:  {value}" if value else label
            g.drawText(QRectF(28, 20 + i * (h - 40) / 6, w - 56, (h - 40) / 6),
                       Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignVCenter, text)
        g.translate(w / 2, h / 2)
        g.rotate(-math.degrees(math.atan2(h, w)))
        font = QFont(g.font())
        font.setBold(True)
        font.setPixelSize(max(12, int(w / 26)))
        g.setFont(font)
        g.setPen(QColor(200, 30, 30, 120))
        g.drawText(QRectF(-w / 2, -30, w, 60), Qt.AlignmentFlag.AlignCenter, MARK)


class PreviewPage(QWidget):
    def __init__(self):
        super().__init__()
        self.payments, self.index = [], 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.addWidget(QLabel("Preview", objectName="title"))
        self.combo = QComboBox()
        self.combo.currentIndexChanged.connect(self.load)
        layout.addWidget(self.combo)
        self.sheet = Sheet()
        layout.addWidget(self.sheet, 1)
        bar = QHBoxLayout()
        button(self, bar, "Previous", lambda: self.move_by(-1))
        self.position = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.position, 1)
        button(self, bar, "Next", lambda: self.move_by(1))
        layout.addLayout(bar)

    def refresh(self):
        self.combo.clear()
        for b in batch_service.list_batches():
            self.combo.addItem(f"{b['batch_code']} ({b['status']})", b["id"])
        self.load()

    def load(self, *_):
        batch_id = self.combo.currentData()
        self.payments = batch_service.batch_payments(batch_id) if batch_id else []
        self.index = 0
        self.move_by(0)

    def move_by(self, step):
        total = len(self.payments)
        self.index = max(0, min(self.index + step, total - 1))
        self.sheet.payment = self.payments[self.index] if total else None
        self.position.setText(f"Record {self.index + 1} of {total}" if total else "")
        self.sheet.update()
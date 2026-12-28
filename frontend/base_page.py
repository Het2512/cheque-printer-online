from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class BasePage(QWidget):
    def __init__(self, title: str, subtitle: str, phase: int):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 32)
        layout.setSpacing(4)
        for text, name in ((title, "title"), (subtitle, "subtitle")):
            label = QLabel(text.replace("&&", "&"))
            label.setObjectName(name)
            layout.addWidget(label)
        card = QFrame()
        card.setObjectName("card")
        note = QLabel(f"This screen is built in Phase {phase}.")
        note.setObjectName("subtitle")
        QVBoxLayout(card).addWidget(note, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(18)
        layout.addWidget(card, 1)

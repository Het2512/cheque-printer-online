
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget
)

from .theme import STYLESHEET

from .batches_page import BatchesPage
from .dashboard import DashboardPage
from .history_page import HistoryPage
from .import_page import ImportPage
from .payments_page import PaymentsPage
from .preview_page import PreviewPage
from .settings_page import SettingsPage
from .simulation_page import SimulationPage
from .cheque_page import ChequePage


NAVIGATION = [
    ("▦", "Dashboard", DashboardPage),
    ("⇧", "Import Payments", ImportPage),
    ("₹", "Payments", PaymentsPage),
    ("▤", "Batch Management", BatchesPage),
    ("◫", "Preview", PreviewPage),
    ("▶", "Simulation", SimulationPage),
    ("◷", "History & Reports", HistoryPage),
    ("⚙", "Settings", SettingsPage),
    ("✎", "Print Cheque", ChequePage),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("ChequeFlow | Payment Management")
        self.resize(1360, 850)
        self.setMinimumSize(1050, 680)


        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # LEFT SIDEBAR
        self.sidebar = QFrame(objectName="sidebar")
        self.sidebar.setFixedWidth(238)

        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(14, 25, 14, 18)
        side.setSpacing(5)

        brand = QLabel("ChequeFlow")
        brand.setObjectName("brand")
        side.addWidget(brand)

        side.addSpacing(25)

        section = QLabel("WORKSPACE")
        section.setObjectName("sidebarSection")
        side.addWidget(section)
        side.addSpacing(8)

        self.pages = QStackedWidget()
        self.buttons = QButtonGroup(self)
        self.buttons.setExclusive(True)

        self.nav_buttons = []

        for index, (icon, name, page_class) in enumerate(NAVIGATION):
            button = QPushButton(f"{icon}   {name}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            self.buttons.addButton(button, index)
            self.nav_buttons.append(button)
            side.addWidget(button)

            self.pages.addWidget(page_class())

        side.addStretch()

        footer = QLabel(
            "●  LOCAL DATABASE\n"
            "   Simulation environment"
        )
        footer.setObjectName("sidebarFooter")
        side.addWidget(footer)

        self.buttons.idClicked.connect(self.navigate)

        # MAIN CONTENT AREA
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # TOP BAR
        topbar = QFrame(objectName="topbar")
        topbar.setFixedHeight(66)

        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(25, 0, 25, 0)

        top_title = QLabel("Payment Operations")
        top_title.setObjectName("topbarTitle")
        top_layout.addWidget(top_title)

        top_layout.addStretch()

        environment = QLabel("SIMULATION ONLY")
        environment.setObjectName("simulationBadge")
        top_layout.addWidget(environment)

        content_layout.addWidget(topbar)
        content_layout.addWidget(self.pages, 1)

        root_layout.addWidget(self.sidebar)
        root_layout.addWidget(content, 1)

        self.setCentralWidget(root)

        self.statusBar().showMessage(
            "ChequeFlow is running | Local database connected"
        )

        self.nav_buttons[0].setChecked(True)
        self.refresh_page(0)

    def navigate(self, index):
        self.pages.setCurrentIndex(index)

    def refresh_page(self, index):
        page = self.pages.widget(index)
        refresh = getattr(page, "refresh", None)

        if callable(refresh):
            refresh()

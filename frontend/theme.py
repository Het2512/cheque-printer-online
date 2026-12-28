
# ChequeFlow - Stripe Inspired Design System

BLUE = "#635BFF"
BLUE_HOVER = "#5145E5"
NAVY = "#0A2540"
INK = "#1A2B3C"
MUTED = "#697386"
BG = "#F6F9FC"
SURFACE = "#FFFFFF"
LINE = "#E6EBF1"
CYAN = "#00A8E8"
GREEN = "#0E9F6E"
AMBER = "#D97706"
RED = "#DC5050"


def _sheet(dark=False):
    if dark:
        bg = "#101827"
        surface = "#182437"
        field = "#202F44"
        ink = "#F0F4FA"
        muted = "#A1AEC0"
        line = "#304157"
        sidebar = "#111D30"
        head = "#202F44"
        selected = "#302C68"
        row_alt = "#1C2A3E"
    else:
        bg = "#F6F9FC"
        surface = "#FFFFFF"
        field = "#FFFFFF"
        ink = "#1A2B3C"
        muted = "#697386"
        line = "#E6EBF1"
        sidebar = "#FFFFFF"
        head = "#F3F6FA"
        selected = "#EFEEFF"
        row_alt = "#FAFBFD"

    return f"""
    QWidget {{
        font-family: "Segoe UI";
        font-size: 10pt;
        color: {ink};
    }}

    QMainWindow, QStackedWidget, QDialog {{
        background: {bg};
    }}

    QLabel {{
        background: transparent;
    }}

    #sidebar {{
        background: {sidebar};
        border-right: 1px solid {line};
    }}

    #brand {{
        font-size: 20pt;
        font-weight: 750;
        color: {NAVY if not dark else "#F5F7FF"};
    }}

    #brandAccent {{
        color: {BLUE};
        font-weight: 800;
    }}

    #sidebarSection {{
        color: {muted};
        font-size: 8pt;
        font-weight: 700;
        letter-spacing: 1px;
        padding-left: 10px;
    }}

    QPushButton#navButton {{
        background: transparent;
        color: {muted};
        text-align: left;
        border: none;
        border-radius: 7px;
        padding: 11px 13px;
        font-size: 9.5pt;
        font-weight: 550;
    }}

    QPushButton#navButton:hover {{
        background: {selected};
        color: {BLUE};
    }}

    QPushButton#navButton:checked {{
        background: {selected};
        color: {BLUE};
        font-weight: 700;
        border-left: 3px solid {BLUE};
        padding-left: 10px;
    }}

    #sidebarFooter {{
        color: {muted};
        font-size: 8.5pt;
        padding: 10px;
        border-top: 1px solid {line};
    }}

    #topbar {{
        background: {surface};
        border-bottom: 1px solid {line};
    }}

    #topbarTitle {{
        color: {ink};
        font-size: 11pt;
        font-weight: 650;
    }}

    #topbarMeta {{
        color: {muted};
        font-size: 9pt;
    }}

    #simulationBadge {{
        background: #FFF7E6;
        color: #A16207;
        border: 1px solid #FDE7B2;
        border-radius: 12px;
        padding: 5px 10px;
        font-size: 8pt;
        font-weight: 700;
    }}

    #pageRoot {{
        background: {bg};
    }}

    #title {{
        color: {ink};
        font-size: 23pt;
        font-weight: 700;
    }}

    #heading {{
        color: {ink};
        font-size: 12pt;
        font-weight: 700;
    }}

    #subtitle {{
        color: {muted};
        font-size: 9pt;
    }}

    #stat {{
        color: {ink};
        font-size: 22pt;
        font-weight: 750;
    }}

    #metricCard {{
        background: {surface};
        border: 1px solid {line};
        border-radius: 11px;
    }}

    #surfaceCard {{
        background: {surface};
        border: 1px solid {line};
        border-radius: 11px;
    }}

    #metricLabel {{
        color: {muted};
        font-size: 9pt;
        font-weight: 550;
    }}

    #metricIcon {{
        background: {selected};
        color: {BLUE};
        border-radius: 8px;
        padding: 5px;
        font-size: 12pt;
        font-weight: 700;
    }}

    #chartTitle {{
        color: {ink};
        font-size: 11pt;
        font-weight: 700;
    }}

    #chartSubtitle {{
        color: {muted};
        font-size: 8.5pt;
    }}

    QLineEdit, QComboBox, QTextEdit {{
        background: {field};
        color: {ink};
        border: 1px solid {line};
        border-radius: 7px;
        padding: 8px 10px;
        selection-background-color: {BLUE};
        selection-color: white;
    }}

    QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
        border: 1px solid {BLUE};
    }}

    QComboBox QAbstractItemView {{
        background: {surface};
        color: {ink};
        selection-background-color: {selected};
        selection-color: {BLUE};
        border: 1px solid {line};
        outline: none;
    }}

    QPushButton {{
        background: {BLUE};
        color: white;
        border: none;
        border-radius: 7px;
        padding: 9px 16px;
        font-weight: 650;
    }}

    QPushButton:hover {{
        background: {BLUE_HOVER};
    }}

    QPushButton:pressed {{
        background: #4438CA;
    }}

    QPushButton:disabled {{
        background: {line};
        color: {muted};
    }}

    QPushButton#secondaryButton {{
        background: {surface};
        color: {ink};
        border: 1px solid {line};
    }}

    QPushButton#secondaryButton:hover {{
        background: {selected};
        color: {BLUE};
        border-color: {BLUE};
    }}

    QTableWidget {{
        background: {surface};
        alternate-background-color: {row_alt};
        color: {ink};
        border: 1px solid {line};
        border-radius: 8px;
        gridline-color: {line};
        selection-background-color: {selected};
        selection-color: {ink};
        outline: none;
    }}

    QTableWidget::item {{
        padding: 8px;
        border-bottom: 1px solid {line};
    }}

    QHeaderView::section {{
        background: {head};
        color: {muted};
        border: none;
        border-bottom: 1px solid {line};
        padding: 11px 9px;
        font-size: 8.5pt;
        font-weight: 700;
    }}

    QTableCornerButton::section {{
        background: {head};
        border: none;
    }}

    QProgressBar {{
        background: {line};
        border: none;
        border-radius: 5px;
        text-align: center;
        min-height: 9px;
        max-height: 9px;
    }}

    QProgressBar::chunk {{
        background: {BLUE};
        border-radius: 5px;
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 9px;
        margin: 0;
    }}

    QScrollBar::handle:vertical {{
        background: {line};
        border-radius: 4px;
        min-height: 25px;
    }}

    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    QStatusBar {{
        background: {surface};
        color: {muted};
        border-top: 1px solid {line};
    }}

    QToolTip {{
        background: {ink};
        color: white;
        border: none;
        padding: 5px;
    }}
    """


STYLESHEET = _sheet(False)
DARK = _sheet(True)

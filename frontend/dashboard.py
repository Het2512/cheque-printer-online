
import sqlite3
from datetime import date

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from backend.dashboard_service import format_inr, get_dashboard

from .theme import BLUE, LINE, MUTED


CARDS = [
    ("payments", "Total payment records", "▦"),
    ("batches", "Total batches", "▤"),
    ("pending", "Pending records", "◷"),
    ("success", "Successful simulations", "✓"),
    ("failed", "Failed records", "!"),
    ("amount", "Total payment amount", "₹"),
]


def create_card(object_name="surfaceCard"):
    frame = QFrame()
    frame.setObjectName(object_name)

    box = QVBoxLayout(frame)
    box.setContentsMargins(18, 16, 18, 16)
    box.setSpacing(10)

    return frame, box


class DashboardPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setObjectName("pageRoot")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # --------------------------------
        # PAGE HEADER
        # --------------------------------

        header = QHBoxLayout()

        title_area = QVBoxLayout()
        title_area.setSpacing(4)

        title = QLabel("Dashboard")
        title.setObjectName("title")

        self.error = QLabel(
            "Overview of your payment operations"
        )
        self.error.setObjectName("subtitle")

        title_area.addWidget(title)
        title_area.addWidget(self.error)

        header.addLayout(title_area)
        header.addStretch()

        layout.addLayout(header)

        # --------------------------------
        # METRIC CARDS
        # --------------------------------

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)

        self.values = {}

        for index, (key, label_text, symbol) in enumerate(CARDS):

            frame, box = create_card("metricCard")

            top = QHBoxLayout()

            label = QLabel(label_text)
            label.setObjectName("metricLabel")

            icon = QLabel(symbol)
            icon.setObjectName("metricIcon")
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon.setFixedSize(36, 36)

            top.addWidget(label)
            top.addStretch()
            top.addWidget(icon)

            value = QLabel("0")
            value.setObjectName("stat")
            value.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )

            box.addLayout(top)
            box.addWidget(value)

            self.values[key] = value

            grid.addWidget(
                frame,
                index // 3,
                index % 3
            )

        layout.addLayout(grid)

        # --------------------------------
        # LOWER DASHBOARD
        # --------------------------------

        lower = QHBoxLayout()
        lower.setSpacing(14)

        # --------------------------------
        # PAYMENT ACTIVITY CHART
        # --------------------------------

        chart_frame, chart_box = create_card()

        chart_title = QLabel("Payment activity")
        chart_title.setObjectName("chartTitle")

        chart_subtitle = QLabel(
            "Monthly payment amount (INR)"
        )
        chart_subtitle.setObjectName("chartSubtitle")

        chart_box.addWidget(chart_title)
        chart_box.addWidget(chart_subtitle)

        self.figure = Figure(
            figsize=(6, 3),
            dpi=100
        )

        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(250)

        chart_box.addWidget(self.canvas)

        lower.addWidget(chart_frame, 3)

        # --------------------------------
        # RECENT ACTIVITY TABLE
        # --------------------------------

        activity_frame, activity_box = create_card()

        activity_title = QLabel("Recent activity")
        activity_title.setObjectName("chartTitle")

        activity_subtitle = QLabel(
            "Latest operations in your workspace"
        )
        activity_subtitle.setObjectName("chartSubtitle")

        activity_box.addWidget(activity_title)
        activity_box.addWidget(activity_subtitle)

        self.table = QTableWidget(0, 3)

        self.table.setHorizontalHeaderLabels([
            "When",
            "Action",
            "Details"
        ])

        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setShowGrid(False)

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setDefaultSectionSize(42)

        activity_box.addWidget(self.table, 1)

        lower.addWidget(activity_frame, 2)

        layout.addLayout(lower, 1)

    # ====================================
    # REFRESH DASHBOARD DATA
    # ====================================

    def refresh(self):

        try:
            data = get_dashboard()

        except sqlite3.Error as exc:
            self.error.setText(
                f"Could not load dashboard: {exc}"
            )
            return

        self.error.setText(
            "Live records from your local database"
        )

        # --------------------------------
        # UPDATE STATISTICS
        # --------------------------------

        for key, label in self.values.items():

            if key == "amount":
                label.setText(
                    format_inr(data[key])
                )
            else:
                label.setText(
                    str(data[key])
                )

        # --------------------------------
        # UPDATE CHART
        # --------------------------------

        self.figure.clear()

        self.figure.patch.set_facecolor("#FFFFFF")

        axes = self.figure.add_subplot(111)
        axes.set_facecolor("#FFFFFF")

        if data["monthly"]:

            months = [
                date.fromisoformat(
                    month + "-01"
                ).strftime("%b %y")
                for month, _ in data["monthly"]
            ]

            amounts = [
                value / 100
                for _, value in data["monthly"]
            ]

            axes.bar(
                months,
                amounts,
                color=BLUE,
                width=0.55,
                edgecolor="none"
            )

            axes.set_ylabel(
                "Amount (₹)",
                fontsize=8,
                color=MUTED
            )

            axes.tick_params(
                axis="x",
                labelsize=8,
                colors=MUTED,
                length=0
            )

            axes.tick_params(
                axis="y",
                labelsize=8,
                colors=MUTED,
                length=0
            )

            axes.yaxis.set_major_formatter(
                FuncFormatter(
                    lambda value, _: f"{value / 100000:g}L"
                )
            )

            axes.grid(
                axis="y",
                color=LINE,
                linewidth=0.8
            )

            axes.set_axisbelow(True)

            for spine in axes.spines.values():
                spine.set_visible(False)

            axes.margins(
                x=0.08,
                y=0.18
            )

        else:

            axes.text(
                0.5,
                0.5,
                "No payment data available yet",
                ha="center",
                va="center",
                color=MUTED,
                fontsize=11,
                transform=axes.transAxes
            )

            axes.set_axis_off()

        self.figure.tight_layout()
        self.canvas.draw_idle()

        # --------------------------------
        # UPDATE RECENT ACTIVITY
        # --------------------------------

        activity = data["activity"]

        self.table.setRowCount(len(activity))

        for row_index, row_data in enumerate(activity):

            for column_index, value in enumerate(row_data):

                item = QTableWidgetItem(str(value))

                # Muted colour for timestamp column
                if column_index == 0:
                    item.setForeground(
                        QColor(MUTED)
                    )

                self.table.setItem(
                    row_index,
                    column_index,
                    item
                )

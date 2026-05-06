from __future__ import annotations

import calendar
from datetime import date
from datetime import timedelta

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from todo_widget.models import Task
from todo_widget.time_utils import now_local, parse_date, parse_iso
from todo_widget.widgets import ExpandableSummary, SectionHeader, TaskItemWidget


class ArchiveWindow(QWidget):
    delete_requested = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Logbook")
        self.resize(560, 620)
        self._tasks: list[Task] = []
        today = date.today()
        self.calendar_month = date(today.year, today.month, 1)
        self.setStyleSheet(
            "QWidget {"
            "background: #FFFFFF;"
            "color: #000000;"
            "font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;"
            "font-size: 13px;"
            "}"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        title = QLabel("Logbook / Archive", self)
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        root.addWidget(title)

        subtitle = QLabel(
            "Older completed tasks are grouped here once they leave the main widget.",
            self,
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #666666;")
        root.addWidget(subtitle)

        self.tabs = QTabWidget(self)
        root.addWidget(self.tabs, 1)

        self.archive_tab = QWidget(self.tabs)
        self.archive_layout = QVBoxLayout(self.archive_tab)
        self.archive_layout.setContentsMargins(0, 0, 0, 0)
        self.archive_layout.setSpacing(0)
        self.tabs.addTab(self.archive_tab, "Archive")

        self.scroll = QScrollArea(self.archive_tab)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.archive_layout.addWidget(self.scroll, 1)

        self.content = QWidget(self.scroll)
        self.scroll.setWidget(self.content)
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(16)

        self.past_week_header = SectionHeader("Past 7 Days", self.content)
        self.content_layout.addWidget(self.past_week_header)
        self.past_week_section = ExpandableSummary("0 Tasks Completed", self.content)
        self.content_layout.addWidget(self.past_week_section)

        self.month_header = SectionHeader("This Month", self.content)
        self.content_layout.addWidget(self.month_header)
        self.month_section = ExpandableSummary("0 Tasks Completed", self.content)
        self.content_layout.addWidget(self.month_section)

        self.content_layout.addStretch(1)

        self.calendar_tab = QWidget(self.tabs)
        calendar_root = QVBoxLayout(self.calendar_tab)
        calendar_root.setContentsMargins(0, 0, 0, 0)
        calendar_root.setSpacing(12)
        self.tabs.addTab(self.calendar_tab, "Calendar View")

        calendar_nav = QHBoxLayout()
        calendar_nav.setContentsMargins(0, 0, 0, 0)
        calendar_nav.setSpacing(8)

        self.prev_month_button = QPushButton("Previous", self.calendar_tab)
        self.prev_month_button.clicked.connect(lambda: self._shift_month(-1))
        calendar_nav.addWidget(self.prev_month_button, 0)

        self.month_label = QLabel("", self.calendar_tab)
        self.month_label.setStyleSheet("font-size: 15px; font-weight: 700;")
        calendar_nav.addWidget(self.month_label, 1)

        self.next_month_button = QPushButton("Next", self.calendar_tab)
        self.next_month_button.clicked.connect(lambda: self._shift_month(1))
        calendar_nav.addWidget(self.next_month_button, 0)
        calendar_root.addLayout(calendar_nav)

        self.calendar_scroll = QScrollArea(self.calendar_tab)
        self.calendar_scroll.setWidgetResizable(True)
        self.calendar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.calendar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        calendar_root.addWidget(self.calendar_scroll, 1)

        self.calendar_content = QWidget(self.calendar_scroll)
        self.calendar_scroll.setWidget(self.calendar_content)
        self.calendar_grid = QGridLayout(self.calendar_content)
        self.calendar_grid.setContentsMargins(0, 0, 0, 0)
        self.calendar_grid.setSpacing(8)
        self.tabs.currentChanged.connect(self._handle_tab_changed)

    def refresh(self, tasks: list[Task]) -> None:
        self._tasks = list(tasks)
        now = now_local()
        one_day_ago = now - timedelta(days=1)
        seven_days_ago = now - timedelta(days=7)

        older_completed = []
        for task in tasks:
            completed_at = parse_iso(task.completed_at)
            if completed_at is None:
                continue
            completed_at = completed_at.astimezone()
            if completed_at <= one_day_ago:
                older_completed.append((task, completed_at))

        past_week = [
            task
            for task, completed_at in older_completed
            if completed_at > seven_days_ago
        ]
        this_month = [
            task
            for task, completed_at in older_completed
            if completed_at <= seven_days_ago
            and completed_at.month == now.month
            and completed_at.year == now.year
        ]

        self.past_week_section.set_title(f"{len(past_week)} Tasks Completed")
        self.past_week_section.set_items(
            [self._archive_task_widget(task) for task in past_week]
        )

        self.month_section.set_title(f"{len(this_month)} Tasks Completed")
        self.month_section.set_items(
            [self._archive_task_widget(task) for task in this_month]
        )
        self._refresh_calendar()

    def reset_calendar_to_current_month(self) -> None:
        today = date.today()
        self.calendar_month = date(today.year, today.month, 1)
        self._refresh_calendar()

    def _handle_tab_changed(self, index: int) -> None:
        if self.tabs.widget(index) == self.calendar_tab:
            self.reset_calendar_to_current_month()

    def _archive_task_widget(self, task: Task) -> TaskItemWidget:
        item = TaskItemWidget(task, completed_style=True)
        item.delete_requested.connect(self.delete_requested)
        return item

    def _shift_month(self, offset: int) -> None:
        month = self.calendar_month.month + offset
        year = self.calendar_month.year
        if month < 1:
            month = 12
            year -= 1
        elif month > 12:
            month = 1
            year += 1
        self.calendar_month = date(year, month, 1)
        self._refresh_calendar()

    def _refresh_calendar(self) -> None:
        while self.calendar_grid.count():
            child = self.calendar_grid.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        self.month_label.setText(self.calendar_month.strftime("%B %Y"))

        for column, day_name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
            label = QLabel(day_name, self.calendar_content)
            label.setStyleSheet("font-weight: 700; color: #666666;")
            self.calendar_grid.addWidget(label, 0, column)

        tasks_by_date: dict[date, list[Task]] = {}
        for task in self._tasks:
            due = parse_date(task.due_date)
            if due is None:
                continue
            if due.year == self.calendar_month.year and due.month == self.calendar_month.month:
                tasks_by_date.setdefault(due, []).append(task)

        weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(
            self.calendar_month.year,
            self.calendar_month.month,
        )
        for row_index, week in enumerate(weeks, start=1):
            for column, day in enumerate(week):
                cell = QFrame(self.calendar_content)
                cell.setObjectName("calendarCell")
                cell.setMinimumHeight(92)
                cell.setFrameShape(QFrame.Shape.NoFrame)
                cell.setStyleSheet(
                    "#calendarCell {"
                    "border: 1px solid #EAEAEA;"
                    "border-radius: 8px;"
                    "background: #FFFFFF;"
                    "}"
                )
                cell_layout = QVBoxLayout(cell)
                cell_layout.setContentsMargins(8, 6, 8, 6)
                cell_layout.setSpacing(4)

                day_label = QLabel(str(day.day), cell)
                if day.month == self.calendar_month.month:
                    day_label.setStyleSheet("font-weight: 700; color: #111111;")
                else:
                    day_label.setStyleSheet("font-weight: 700; color: #BBBBBB;")
                cell_layout.addWidget(day_label)

                for task in tasks_by_date.get(day, []):
                    status = "Done" if task.is_completed else "Open"
                    row = QWidget(cell)
                    row_layout = QHBoxLayout(row)
                    row_layout.setContentsMargins(0, 0, 0, 0)
                    row_layout.setSpacing(4)

                    task_label = QLabel(f"{status}: {task.headline}", row)
                    task_label.setWordWrap(True)
                    color = "#888888" if task.is_completed else "#333333"
                    task_label.setStyleSheet(f"font-size: 11px; color: {color};")
                    row_layout.addWidget(task_label, 1)

                    delete_button = QPushButton("Del", row)
                    delete_button.setFixedSize(30, 20)
                    delete_button.setToolTip("Delete task")
                    delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
                    delete_button.clicked.connect(
                        lambda _checked=False, task_id=task.id: self.delete_requested.emit(task_id)
                    )
                    delete_button.setStyleSheet(
                        "QPushButton {"
                        "border: 1px solid #E3E3E3;"
                        "border-radius: 6px;"
                        "color: #777777;"
                        "font-size: 10px;"
                        "padding: 0;"
                        "}"
                        "QPushButton:hover {"
                        "background: #FFF4F4;"
                        "border-color: #E1B7B7;"
                        "color: #9A3A3A;"
                        "}"
                    )
                    row_layout.addWidget(delete_button, 0, Qt.AlignmentFlag.AlignTop)
                    cell_layout.addWidget(row)

                cell_layout.addStretch(1)
                self.calendar_grid.addWidget(cell, row_index, column)

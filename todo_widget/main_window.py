from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from PyQt6.QtCore import QDate, QPoint, QSize, Qt
from PyQt6.QtGui import QAction, QCloseEvent, QFont
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDateEdit,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QStyle,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from todo_widget.archive_window import ArchiveWindow
from todo_widget.models import Task
from todo_widget.storage import JsonStorage
from todo_widget.time_utils import now_local, parse_iso, to_iso
from todo_widget.widgets import SectionHeader, TaskComposer, TaskEditDialog, TaskItemWidget

APP_TITLE = "Panoptical To-Do"
DATA_PATH = Path(__file__).resolve().parent.parent / "data.json"
APP_FONT_STACK = '"Segoe UI", "Microsoft YaHei", sans-serif'
DEFAULT_EXPANDED_WIDTH = 430
DEFAULT_EXPANDED_HEIGHT = 780
MIN_EXPANDED_WIDTH = 410
MIN_EXPANDED_HEIGHT = 720
MINI_BAR_WIDTH = 220
MINI_BAR_HEIGHT = 44


class HeaderBar(QFrame):
    def __init__(self, parent: "TodoWidgetWindow") -> None:
        super().__init__(parent)
        self.window_ref = parent
        self.setObjectName("headerBar")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(8)

        self.collapse_button = QPushButton(">", self)
        self.collapse_button.setFixedSize(24, 24)
        self.collapse_button.clicked.connect(parent.toggle_collapsed)
        layout.addWidget(self.collapse_button, 0)

        self.title_label = QLabel(APP_TITLE, self)
        self.title_label.setMinimumWidth(145)
        self.title_label.setStyleSheet("font-weight: 700; color: #111111;")
        layout.addWidget(self.title_label, 1)

        self.archive_button = QPushButton("Logbook", self)
        self.archive_button.clicked.connect(parent.show_archive)
        layout.addWidget(self.archive_button, 0)

        self.hide_button = QPushButton("Tray", self)
        self.hide_button.clicked.connect(parent.hide_to_tray)
        layout.addWidget(self.hide_button, 0)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.window_ref.start_drag(event.globalPosition().toPoint())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.window_ref.perform_drag(event.globalPosition().toPoint())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self.window_ref.end_drag()
        super().mouseReleaseEvent(event)


class CollapsedMiniBar(QFrame):
    def __init__(self, parent: "TodoWidgetWindow") -> None:
        super().__init__(parent)
        self.window_ref = parent
        self.press_pos: QPoint | None = None
        self.setObjectName("collapsedMiniBar")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setFixedSize(MINI_BAR_WIDTH, MINI_BAR_HEIGHT)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 10, 0)
        layout.setSpacing(8)

        left_spacer = QWidget(self)
        left_spacer.setFixedWidth(34)
        layout.addWidget(left_spacer, 0)

        self.title_label = QLabel(APP_TITLE, self)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("font-weight: 700; color: #111111;")
        layout.addWidget(self.title_label, 1)

        self.expand_button = QPushButton("[+]", self)
        self.expand_button.setFixedSize(34, 26)
        self.expand_button.setToolTip("Expand")
        self.expand_button.clicked.connect(parent.expand_from_mini_bar)
        self.expand_button.setStyleSheet(
            "QPushButton {"
            "border: 1px solid #E2E2E2;"
            "border-radius: 8px;"
            "background: #FFFFFF;"
            "padding: 0;"
            "font-weight: 700;"
            "color: #333333;"
            "}"
            "QPushButton:hover { background: #F6F6F6; }"
        )
        layout.addWidget(self.expand_button, 0)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.press_pos = event.globalPosition().toPoint()
            self.window_ref.start_mini_bar_drag(self.press_pos)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.window_ref.perform_drag(event.globalPosition().toPoint())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        release_pos = event.globalPosition().toPoint()
        moved = False
        if self.press_pos is not None:
            moved = (release_pos - self.press_pos).manhattanLength() > 4
        self.press_pos = None
        self.window_ref.end_drag()
        if event.button() == Qt.MouseButton.LeftButton and not moved:
            self.window_ref.expand_from_mini_bar()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class VerticalResizeHandle(QFrame):
    def __init__(self, parent: "TodoWidgetWindow") -> None:
        super().__init__(parent)
        self.window_ref = parent
        self.start_global_y = 0
        self.start_height = 0
        self.setFixedHeight(12)
        self.setCursor(Qt.CursorShape.SizeVerCursor)
        self.setObjectName("verticalResizeHandle")

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.start_global_y = int(event.globalPosition().y())
            self.start_height = self.window_ref.height()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if event.buttons() & Qt.MouseButton.LeftButton:
            delta = int(event.globalPosition().y()) - self.start_global_y
            self.window_ref.resize_vertically(self.start_height + delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self.window_ref.save_state()
        super().mouseReleaseEvent(event)


class TodoWidgetWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.storage = JsonStorage(DATA_PATH)
        self.archive_window = ArchiveWindow()
        self.archive_window.delete_requested.connect(self.delete_task)
        self.drag_offset: QPoint | None = None
        self.expanded_size = QSize(DEFAULT_EXPANDED_WIDTH, DEFAULT_EXPANDED_HEIGHT)
        self.expanded_pos = QPoint(120, 120)
        self.is_collapsed = False
        self.tasks: list[Task] = []
        self.tray_icon: QSystemTrayIcon | None = None
        self._quitting = False
        self._applying_geometry = False

        self._load_state()
        self._build_ui()
        self._apply_loaded_window_state()
        self.refresh_views()
        self._setup_tray()

    def _load_state(self) -> None:
        state = self.storage.load()
        self.window_state = state["window"]
        self.tasks = [Task.from_dict(item) for item in state.get("tasks", [])]

    def _build_ui(self) -> None:
        self.setWindowTitle(APP_TITLE)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            """
            QWidget {
                background: #FFFFFF;
                color: #000000;
                font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
                font-size: 13px;
            }
            QPushButton {
                background: #FFFFFF;
                color: #111111;
                border: 1px solid #DDDDDD;
                border-radius: 10px;
                padding: 6px 10px;
            }
            QPushButton:hover {
                background: #F6F6F6;
            }
            QTextEdit {
                border: 1px solid #E6E6E6;
                border-radius: 14px;
                padding: 10px;
                font-size: 13px;
                background: #FFFFFF;
            }
            QScrollArea {
                border: none;
                background: #FFFFFF;
            }
            #rootFrame {
                border: 1px solid #E8E8E8;
                border-radius: 18px;
                background: #FFFFFF;
            }
            #collapsedMiniBar {
                background: #FFFFFF;
                border: 1px solid #E1E1E1;
                border-radius: 20px;
            }
            #headerBar {
                border-bottom: 1px solid #EFEFEF;
                background: #FFFFFF;
                border-top-left-radius: 18px;
                border-top-right-radius: 18px;
            }
            #verticalResizeHandle {
                background: #FFFFFF;
                border-top: 1px solid #F0F0F0;
                border-bottom-left-radius: 18px;
                border-bottom-right-radius: 18px;
            }
            #verticalResizeHandle:hover {
                background: #F8F8F8;
            }
            """
        )

        self.outer_layout = QVBoxLayout(self)
        self.outer_layout.setContentsMargins(8, 8, 8, 8)
        self.outer_layout.setSpacing(0)

        self.root_frame = QFrame(self)
        self.root_frame.setObjectName("rootFrame")
        self.outer_layout.addWidget(self.root_frame)

        self.root_layout = QVBoxLayout(self.root_frame)
        self.root_layout.setContentsMargins(0, 0, 0, 0)
        self.root_layout.setSpacing(0)

        self.collapsed_bar = CollapsedMiniBar(self)
        self.collapsed_bar.setVisible(False)
        self.root_layout.addWidget(self.collapsed_bar, 0)

        self.header = HeaderBar(self)
        self.root_layout.addWidget(self.header, 0)

        self.body = QWidget(self.root_frame)
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(14, 14, 14, 14)
        body_layout.setSpacing(14)

        intro = QLabel(
            "A floating scratchpad for tasks and notes. Use Ctrl+Enter to save a task.",
            self.body,
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #666666;")
        body_layout.addWidget(intro)

        self.composer = TaskComposer(self.body)
        self.composer.setFixedHeight(110)
        self.composer.submitted.connect(self.add_task_from_input)
        body_layout.addWidget(self.composer)

        composer_actions = QHBoxLayout()
        composer_actions.setContentsMargins(0, 0, 0, 0)
        composer_actions.setSpacing(8)

        self.add_button = QPushButton("Add Task", self.body)
        self.add_button.clicked.connect(self.add_task_from_input)
        composer_actions.addWidget(self.add_button, 0)

        self.due_checkbox = QCheckBox("Due", self.body)
        composer_actions.addWidget(self.due_checkbox, 0)

        self.due_date_edit = QDateEdit(self.body)
        self.due_date_edit.setCalendarPopup(True)
        self.due_date_edit.setDisplayFormat("MMM d, yyyy")
        self.due_date_edit.setDate(QDate.currentDate())
        self.due_date_edit.setEnabled(False)
        self.due_checkbox.toggled.connect(self.due_date_edit.setEnabled)
        composer_actions.addWidget(self.due_date_edit, 0)

        composer_actions.addStretch(1)
        body_layout.addLayout(composer_actions)

        self.scroll = QScrollArea(self.body)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        body_layout.addWidget(self.scroll, 1)

        self.scroll_content = QWidget(self.scroll)
        self.scroll.setWidget(self.scroll_content)
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_layout.setSpacing(12)

        self.active_header = SectionHeader("Active", self.scroll_content)
        self.scroll_layout.addWidget(self.active_header)

        self.active_container = QWidget(self.scroll_content)
        self.active_layout = QVBoxLayout(self.active_container)
        self.active_layout.setContentsMargins(0, 0, 0, 0)
        self.active_layout.setSpacing(10)
        self.scroll_layout.addWidget(self.active_container)

        self.completed_header = SectionHeader("Completed Today", self.scroll_content)
        self.scroll_layout.addWidget(self.completed_header)

        self.completed_container = QWidget(self.scroll_content)
        self.completed_layout = QVBoxLayout(self.completed_container)
        self.completed_layout.setContentsMargins(0, 0, 0, 0)
        self.completed_layout.setSpacing(10)
        self.scroll_layout.addWidget(self.completed_container)
        self.scroll_layout.addStretch(1)

        self.root_layout.addWidget(self.body, 1)

        self.resize_handle = VerticalResizeHandle(self)
        self.root_layout.addWidget(self.resize_handle, 0)

    def _sync_scroll_content_width(self) -> None:
        if hasattr(self, "scroll") and hasattr(self, "scroll_content"):
            self.scroll_content.setFixedWidth(self.scroll.viewport().width())

    def _apply_loaded_window_state(self) -> None:
        x = int(self.window_state.get("x", 120))
        y = int(self.window_state.get("y", 120))
        current_pos = QPoint(x, y)
        expanded_x = int(self.window_state.get("expanded_x", x))
        expanded_y = int(self.window_state.get("expanded_y", y))
        width = max(int(self.window_state.get("expanded_width", DEFAULT_EXPANDED_WIDTH)), MIN_EXPANDED_WIDTH)
        height = max(int(self.window_state.get("expanded_height", DEFAULT_EXPANDED_HEIGHT)), MIN_EXPANDED_HEIGHT)
        self.expanded_size = QSize(width, height)
        self.expanded_pos = QPoint(expanded_x, expanded_y)
        self._applying_geometry = True
        self.resize(width, height)
        self.move(expanded_x, expanded_y)
        self._applying_geometry = False
        self.is_collapsed = bool(self.window_state.get("collapsed", False))
        if self.is_collapsed:
            self.set_collapsed(True, save=False)
            self.move(current_pos)
        else:
            self.set_collapsed(False, save=False)

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView)
        self.setWindowIcon(icon)

        self.tray_icon = QSystemTrayIcon(icon, self)
        menu = QMenu(self)

        show_action = QAction("Show Widget", self)
        show_action.triggered.connect(self.show_from_tray)
        menu.addAction(show_action)

        hide_action = QAction("Hide to Tray", self)
        hide_action.triggered.connect(self.hide_to_tray)
        menu.addAction(hide_action)

        menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._handle_tray_activation)
        self.tray_icon.setToolTip(APP_TITLE)
        self.tray_icon.show()

    def _handle_tray_activation(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide_to_tray()
            else:
                self.show_from_tray()

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            child = layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

    def refresh_views(self) -> None:
        self._clear_layout(self.active_layout)
        self._clear_layout(self.completed_layout)

        now = now_local()
        cutoff = now - timedelta(days=1)

        active_tasks = [task for task in self.tasks if not task.is_completed]
        active_tasks.sort(
            key=lambda task: parse_iso(task.created_at) or now,
            reverse=True,
        )

        completed_today = []
        for task in self.tasks:
            completed_at = parse_iso(task.completed_at)
            if completed_at is not None and completed_at.astimezone() > cutoff:
                completed_today.append(task)

        completed_today.sort(
            key=lambda task: parse_iso(task.completed_at) or now,
            reverse=True,
        )

        if not active_tasks:
            empty = QLabel("No active tasks yet.", self.active_container)
            empty.setStyleSheet("color: #777777;")
            self.active_layout.addWidget(empty)
        else:
            for task in active_tasks:
                item = TaskItemWidget(task, completed_style=False, parent=self.active_container)
                item.toggled.connect(self.set_task_completed)
                item.details_changed.connect(self.update_task_details)
                item.edit_requested.connect(self.open_task_editor)
                item.delete_requested.connect(self.delete_task)
                self.active_layout.addWidget(item)

        if not completed_today:
            empty = QLabel("Nothing completed in the last 24 hours.", self.completed_container)
            empty.setStyleSheet("color: #999999;")
            self.completed_layout.addWidget(empty)
        else:
            for task in completed_today:
                item = TaskItemWidget(task, completed_style=True, parent=self.completed_container)
                item.toggled.connect(self.set_task_completed)
                item.details_changed.connect(self.update_task_details)
                item.edit_requested.connect(self.open_task_editor)
                item.delete_requested.connect(self.delete_task)
                self.completed_layout.addWidget(item)

        self.archive_window.refresh(self.tasks)
        self._sync_scroll_content_width()

    def parse_task_text(self, text: str) -> tuple[str, str]:
        lines = [line.rstrip() for line in text.splitlines()]
        meaningful_lines = [line for line in lines if line.strip()]
        if not meaningful_lines:
            return "", ""

        first_line = meaningful_lines[0].strip()
        remaining_lines = meaningful_lines[1:]

        if first_line.startswith("*") and first_line.endswith("*") and len(first_line) > 2:
            headline = first_line[1:-1].strip()
            details = "\n".join(remaining_lines).strip()
        else:
            headline = first_line
            details = "\n".join(remaining_lines).strip()

        return headline, details

    def add_task_from_input(self) -> None:
        raw_text = self.composer.toPlainText().strip()
        if not raw_text:
            return

        headline, details = self.parse_task_text(raw_text)
        if not headline:
            return

        task = Task(
            id=str(uuid4()),
            raw_text=raw_text,
            headline=headline,
            details=details,
            created_at=to_iso(now_local()),
            completed_at=None,
            due_date=self._selected_due_date(),
        )
        self.tasks.append(task)
        self.composer.clear()
        self.due_checkbox.setChecked(False)
        self.refresh_views()
        self.save_state()

    def delete_task(self, task_id: str) -> None:
        self.tasks = [task for task in self.tasks if task.id != task_id]
        self.refresh_views()
        self.save_state()

    def set_task_completed(self, task_id: str, checked: bool) -> None:
        for task in self.tasks:
            if task.id == task_id:
                task.completed_at = to_iso(now_local()) if checked else None
                break

        self.refresh_views()
        self.save_state()

    def update_task_details(self, task_id: str, details: str) -> None:
        for task in self.tasks:
            if task.id == task_id:
                task.details = details
                task.raw_text = self._compose_raw_text(task.headline, task.details)
                break

        self.refresh_views()
        self.save_state()

    def open_task_editor(self, task_id: str) -> None:
        task = self._find_task(task_id)
        if task is None:
            return

        dialog = TaskEditDialog(task, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        headline, details, due_date = dialog.values()
        if not headline:
            return

        task.headline = headline
        task.details = details
        task.raw_text = self._compose_raw_text(headline, details)
        task.due_date = due_date
        self.refresh_views()
        self.save_state()

    def _find_task(self, task_id: str) -> Task | None:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def _selected_due_date(self) -> str | None:
        if not self.due_checkbox.isChecked():
            return None
        return self.due_date_edit.date().toString("yyyy-MM-dd")

    @staticmethod
    def _compose_raw_text(headline: str, details: str) -> str:
        if details:
            return f"{headline}\n{details}"
        return headline

    def show_archive(self) -> None:
        self.archive_window.reset_calendar_to_current_month()
        self.archive_window.refresh(self.tasks)
        self._center_archive_window()
        self.archive_window.show()
        self.archive_window.raise_()
        self.archive_window.activateWindow()

    def _center_archive_window(self) -> None:
        center_point = self.frameGeometry().center()
        screen = QApplication.screenAt(center_point) or QApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        frame = self.archive_window.frameGeometry()
        center = available.center()
        frame.moveCenter(center)
        self.archive_window.move(frame.topLeft())

    def start_drag(self, global_pos: QPoint) -> None:
        if self.is_collapsed:
            return
        self.drag_offset = global_pos - self.frameGeometry().topLeft()

    def start_mini_bar_drag(self, global_pos: QPoint) -> None:
        self.drag_offset = global_pos - self.frameGeometry().topLeft()

    def perform_drag(self, global_pos: QPoint) -> None:
        if self.drag_offset is None:
            return
        self.move(global_pos - self.drag_offset)

    def end_drag(self) -> None:
        if self.drag_offset is not None:
            self.drag_offset = None
            self.save_state()

    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self.is_collapsed)

    def expand_from_mini_bar(self) -> None:
        if self.is_collapsed:
            self.set_collapsed(False)

    def set_collapsed(self, collapsed: bool, save: bool = True) -> None:
        if collapsed == self.is_collapsed and save:
            self.save_state()
            return

        self._applying_geometry = True
        if not collapsed:
            current_pos = self.pos()
            self.is_collapsed = False
            self.outer_layout.setContentsMargins(8, 8, 8, 8)
            self.root_frame.setStyleSheet("")
            self.collapsed_bar.setVisible(False)
            self.header.setVisible(True)
            self.body.setVisible(True)
            self.header.title_label.setVisible(True)
            self.header.archive_button.setVisible(True)
            self.header.hide_button.setVisible(True)
            self.header.collapse_button.setText("▶")
            self.resize_handle.setVisible(True)
            self.setFixedSize(self.expanded_size)
            self.move(self.expanded_pos)
            self.move(current_pos)
            self.expanded_pos = current_pos
            self.setMinimumSize(MIN_EXPANDED_WIDTH, MIN_EXPANDED_HEIGHT)
            self.setMaximumSize(16777215, 16777215)
            self.header.collapse_button.setText(">")
        else:
            if self.width() > 60 and self.height() > 60:
                self.expanded_size = self.size()
                self.expanded_pos = self.pos()
            self.is_collapsed = True
            self.outer_layout.setContentsMargins(0, 0, 0, 0)
            self.root_frame.setStyleSheet("border: none; background: transparent;")
            self.collapsed_bar.setVisible(True)
            self.header.setVisible(False)
            self.body.setVisible(False)
            self.header.title_label.setVisible(False)
            self.header.archive_button.setVisible(False)
            self.header.hide_button.setVisible(False)
            self.header.collapse_button.setText("◀")
            self.resize_handle.setVisible(False)
            self.setMinimumSize(MINI_BAR_WIDTH, MINI_BAR_HEIGHT)
            self.setMaximumSize(MINI_BAR_WIDTH, MINI_BAR_HEIGHT)
            self.setFixedSize(MINI_BAR_WIDTH, MINI_BAR_HEIGHT)
            self.move(self.expanded_pos)

        self._applying_geometry = False
        if save:
            self.save_state()

    def hide_to_tray(self) -> None:
        self.hide()
        if self.tray_icon is not None:
            self.tray_icon.showMessage(
                APP_TITLE,
                "The widget is still running here.",
                QSystemTrayIcon.MessageIcon.NoIcon,
                1500,
            )

    def show_from_tray(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def quit_app(self) -> None:
        self._quitting = True
        if self.tray_icon is not None:
            self.tray_icon.hide()
        self.archive_window.close()
        QApplication.instance().quit()

    def resize_vertically(self, requested_height: int) -> None:
        if self.is_collapsed:
            return
        height = max(requested_height, MIN_EXPANDED_HEIGHT)
        self.resize(self.width(), height)

    def save_state(self) -> None:
        x = self.x()
        y = self.y()
        if not self.is_collapsed:
            self.expanded_size = self.size()
            self.expanded_pos = self.pos()

        state = {
            "window": {
                "x": x,
                "y": y,
                "expanded_x": self.expanded_pos.x(),
                "expanded_y": self.expanded_pos.y(),
                "expanded_width": self.expanded_size.width(),
                "expanded_height": self.expanded_size.height(),
                "collapsed": self.is_collapsed,
            },
            "tasks": [task.to_dict() for task in self.tasks],
        }
        self.storage.save(state)

    def moveEvent(self, event) -> None:  # type: ignore[override]
        super().moveEvent(event)
        if self.isVisible() and not self._applying_geometry:
            self.save_state()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._sync_scroll_content_width()
        if self.isVisible() and not self.is_collapsed and not self._applying_geometry:
            self.expanded_size = self.size()
            self.save_state()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._quitting:
            super().closeEvent(event)
            return

        event.ignore()
        self.hide_to_tray()


def run() -> None:
    app = QApplication.instance() or QApplication([])
    font = QFont("Segoe UI")
    font.setStyleHint(QFont.StyleHint.SansSerif)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)
    app.setQuitOnLastWindowClosed(False)
    window = TodoWidgetWindow()
    window.show()
    app.exec()

from __future__ import annotations

from html import escape

from PyQt6.QtCore import QDate, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QKeyEvent, QTextCursor
from PyQt6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from todo_widget.models import Task
from todo_widget.time_utils import format_due_date, parse_date, relative_time


class TaskComposer(QTextEdit):
    submitted = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptRichText(False)
        self.setPlaceholderText(
            "Type a task, then press Ctrl+Enter to add.\n"
            "Use *Headline* on the first line for a bold title.\n"
            "Use - [ ] item or - item for subtasks."
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.submitted.emit()
                return

        if event.key() == Qt.Key.Key_B and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.toggle_current_line_headline()
            return

        super().keyPressEvent(event)

    def toggle_current_line_headline(self) -> None:
        cursor = self.textCursor()
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        line = cursor.selectedText().replace("\u2029", "\n").strip()
        if not line:
            return

        if line.startswith("*") and line.endswith("*") and len(line) >= 2:
            new_line = line[1:-1].strip()
        else:
            new_line = f"*{line}*"

        cursor.insertText(new_line)


class SectionHeader(QLabel):
    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        font = QFont("Segoe UI", 9)
        font.setBold(True)
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        self.setFont(font)
        self.setStyleSheet("color: #666666; letter-spacing: 1px; text-transform: uppercase;")


class TaskItemWidget(QFrame):
    toggled = pyqtSignal(str, bool)
    edit_requested = pyqtSignal(str)
    details_changed = pyqtSignal(str, str)
    delete_requested = pyqtSignal(str)

    def __init__(self, task: Task, completed_style: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.task = task
        self.completed_style = completed_style
        self.setObjectName("taskCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setFrameShape(QFrame.Shape.NoFrame)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        self.checkbox = QCheckBox(self)
        self.checkbox.setChecked(task.is_completed)
        self.checkbox.stateChanged.connect(self._emit_toggle)
        layout.addWidget(self.checkbox, 0)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(6)

        self.headline_label = QLabel(self._headline_html(), self)
        self.headline_label.setMinimumWidth(0)
        self.headline_label.setWordWrap(True)
        self.headline_label.setTextFormat(Qt.TextFormat.RichText)
        self.headline_label.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )
        text_layout.addWidget(self.headline_label)

        self.details_container = QWidget(self)
        self.details_layout = QVBoxLayout(self.details_container)
        self.details_layout.setContentsMargins(0, 2, 0, 0)
        self.details_layout.setSpacing(4)
        self._build_detail_rows()
        self.details_container.setVisible(bool(task.details.strip()))
        text_layout.addWidget(self.details_container)

        subtask_summary = self._subtask_summary()
        if subtask_summary:
            self.subtask_summary_label = QLabel(subtask_summary, self)
            self.subtask_summary_label.setStyleSheet("color: #777777; font-size: 11px;")
            text_layout.addWidget(self.subtask_summary_label)

        if task.is_completed:
            stamp_text = f"Completed {relative_time(task.completed_at)}"
        else:
            stamp_text = relative_time(task.created_at)

        due_text = format_due_date(task.due_date)
        if due_text:
            stamp_text = f"{stamp_text}  |  {due_text}"

        self.timestamp_label = QLabel(stamp_text, self)
        self.timestamp_label.setStyleSheet("color: #888888; font-size: 11px;")
        text_layout.addWidget(self.timestamp_label)

        layout.addLayout(text_layout, 1)

        self.delete_button = QPushButton("X", self)
        self.delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_button.setFixedSize(34, 24)
        self.delete_button.setToolTip("Delete task")
        self.delete_button.clicked.connect(lambda: self.delete_requested.emit(self.task.id))
        self.delete_button.setStyleSheet(
            "QPushButton {"
            "background: #FFFFFF;"
            "border: 1px solid #E3E3E3;"
            "border-radius: 8px;"
            "color: #777777;"
            "font-size: 11px;"
            "font-weight: 700;"
            "padding: 0;"
            "}"
            "QPushButton:hover {"
            "background: #FFF4F4;"
            "border-color: #E1B7B7;"
            "color: #9A3A3A;"
            "}"
        )
        layout.addWidget(self.delete_button, 0, Qt.AlignmentFlag.AlignTop)

        if completed_style:
            self.setStyleSheet(
                "#taskCard {"
                "background: #FAFAFA;"
                "border: 1px solid #EEEEEE;"
                "border-radius: 12px;"
                "}"
            )
        else:
            self.setStyleSheet(
                "#taskCard {"
                "background: #FFFFFF;"
                "border: 1px solid #EBEBEB;"
                "border-radius: 12px;"
                "}"
            )

    def _headline_html(self) -> str:
        headline = escape(self.task.headline or "Untitled Task")
        color = "#999999" if self.completed_style else "#000000"

        if self.completed_style:
            return f"<span style='font-weight: 700; text-decoration: line-through; color: {color};'>{headline}</span>"
        return f"<span style='font-weight: 700; color: {color};'>{headline}</span>"

    def _build_detail_rows(self) -> None:
        detail_color = "#A0A0A0" if self.completed_style else "#444444"
        lines = self.task.details.splitlines()
        for index, line in enumerate(lines):
            checkbox_state = self._subtask_state(line)
            if checkbox_state is None:
                label = QLabel(escape(line), self.details_container)
                label.setMinimumWidth(0)
                label.setWordWrap(True)
                label.setTextFormat(Qt.TextFormat.RichText)
                label.setSizePolicy(
                    QSizePolicy.Policy.Ignored,
                    QSizePolicy.Policy.Preferred,
                )
                decoration = "text-decoration: line-through;" if self.completed_style else ""
                label.setStyleSheet(f"color: {detail_color}; {decoration}")
                self.details_layout.addWidget(label)
                continue

            checked, text = checkbox_state
            row = QWidget(self.details_container)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 0, 0, 0)
            row_layout.setSpacing(8)

            checkbox = QCheckBox(row)
            checkbox.setChecked(checked)
            checkbox.setEnabled(not self.completed_style)
            checkbox.setStyleSheet("QCheckBox::indicator { width: 14px; height: 14px; }")
            checkbox.toggled.connect(
                lambda is_checked, line_index=index: self._emit_subtask_change(
                    line_index,
                    is_checked,
                )
            )
            row_layout.addWidget(checkbox, 0, Qt.AlignmentFlag.AlignTop)

            subtask_label = QLabel(escape(text), row)
            subtask_label.setMinimumWidth(0)
            subtask_label.setWordWrap(True)
            subtask_label.setTextFormat(Qt.TextFormat.RichText)
            subtask_label.setSizePolicy(
                QSizePolicy.Policy.Ignored,
                QSizePolicy.Policy.Preferred,
            )
            subtask_label.setStyleSheet("color: #333333; font-size: 12px;")
            row_layout.addWidget(subtask_label, 1)
            self.details_layout.addWidget(row)

        self.adjustSize()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self.updateGeometry()

    def _emit_subtask_change(self, line_index: int, checked: bool) -> None:
        lines = self.task.details.splitlines()
        if line_index >= len(lines):
            return
        marker = "- [x]" if checked else "- [ ]"
        text = self._subtask_state(lines[line_index])
        if text is None:
            return
        lines[line_index] = f"{marker} {text[1]}"
        self.details_changed.emit(self.task.id, "\n".join(lines))

    def _subtask_summary(self) -> str:
        states = [
            state
            for state in (self._subtask_state(line) for line in self.task.details.splitlines())
            if state is not None
        ]
        if not states:
            return ""
        completed = sum(1 for checked, _ in states if checked)
        return f"{completed}/{len(states)} subtasks"

    @staticmethod
    def _subtask_state(line: str) -> tuple[bool, str] | None:
        stripped = line.strip()
        lowered = stripped.lower()
        if lowered.startswith("- [ ] "):
            return False, stripped[6:].strip()
        if lowered.startswith("- [x] "):
            return True, stripped[6:].strip()
        if stripped.startswith("- ") and len(stripped) > 2:
            return False, stripped[2:].strip()
        return None

    def _emit_toggle(self, state: int) -> None:
        self.toggled.emit(self.task.id, bool(state))

    def mouseDoubleClickEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.edit_requested.emit(self.task.id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class TaskEditDialog(QDialog):
    def __init__(self, task: Task, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Task")
        self.resize(460, 460)
        self.setStyleSheet(
            """
            QDialog, QWidget {
                background: #FFFFFF;
                color: #111111;
                font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
            }
            QLineEdit, QTextEdit, QDateEdit {
                border: 1px solid #E3E3E3;
                border-radius: 8px;
                padding: 8px;
                background: #FFFFFF;
            }
            QPushButton {
                background: #FFFFFF;
                border: 1px solid #DADADA;
                border-radius: 8px;
                padding: 6px 12px;
            }
            QPushButton:hover { background: #F6F6F6; }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        headline_label = QLabel("Headline", self)
        headline_label.setStyleSheet("font-weight: 700; color: #555555;")
        root.addWidget(headline_label)

        self.headline_edit = QLineEdit(task.headline, self)
        root.addWidget(self.headline_edit)

        details_label = QLabel("Details", self)
        details_label.setStyleSheet("font-weight: 700; color: #555555;")
        root.addWidget(details_label)

        self.details_edit = QTextEdit(self)
        self.details_edit.setAcceptRichText(False)
        self.details_edit.setPlainText(task.details)
        root.addWidget(self.details_edit, 1)

        due_row = QHBoxLayout()
        due_row.setContentsMargins(0, 0, 0, 0)
        due_row.setSpacing(8)
        self.due_checkbox = QCheckBox("Due date", self)
        due_row.addWidget(self.due_checkbox, 0)

        self.due_date_edit = QDateEdit(self)
        self.due_date_edit.setCalendarPopup(True)
        self.due_date_edit.setDisplayFormat("MMM d, yyyy")
        due = parse_date(task.due_date)
        if due is None:
            self.due_date_edit.setDate(QDate.currentDate())
            self.due_checkbox.setChecked(False)
        else:
            self.due_date_edit.setDate(QDate(due.year, due.month, due.day))
            self.due_checkbox.setChecked(True)
        self.due_date_edit.setEnabled(self.due_checkbox.isChecked())
        self.due_checkbox.toggled.connect(self.due_date_edit.setEnabled)
        due_row.addWidget(self.due_date_edit, 0)
        due_row.addStretch(1)
        root.addLayout(due_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def values(self) -> tuple[str, str, str | None]:
        headline = self.headline_edit.text().strip()
        details = self.details_edit.toPlainText().strip()
        due_date = None
        if self.due_checkbox.isChecked():
            due_date = self.due_date_edit.date().toString("yyyy-MM-dd")
        return headline, details, due_date


class ExpandableSummary(QWidget):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.details_visible = False

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        self.title_label = QLabel(title, self)
        self.title_label.setStyleSheet("font-weight: 700; color: #111111;")
        header.addWidget(self.title_label, 1)

        self.toggle_button = QPushButton("Show", self)
        self.toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_button.clicked.connect(self.toggle)
        self.toggle_button.setStyleSheet(
            "QPushButton {"
            "background: transparent;"
            "border: 1px solid #DADADA;"
            "border-radius: 10px;"
            "padding: 3px 10px;"
            "color: #444444;"
            "}"
        )
        header.addWidget(self.toggle_button, 0)

        self.layout.addLayout(header)

        self.detail_container = QWidget(self)
        self.detail_layout = QVBoxLayout(self.detail_container)
        self.detail_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_layout.setSpacing(8)
        self.detail_container.setVisible(False)
        self.layout.addWidget(self.detail_container)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title)

    def set_items(self, items: list[QWidget]) -> None:
        while self.detail_layout.count():
            child = self.detail_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        if not items:
            empty = QLabel("No tasks in this range.", self.detail_container)
            empty.setStyleSheet("color: #777777;")
            self.detail_layout.addWidget(empty)
            return

        for item in items:
            self.detail_layout.addWidget(item)

    def toggle(self) -> None:
        self.details_visible = not self.details_visible
        self.detail_container.setVisible(self.details_visible)
        self.toggle_button.setText("Hide" if self.details_visible else "Show")

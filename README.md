# Panoptical To-Do

Panoptical To-Do is a minimalist, always-on-top, frameless Windows desktop to-do widget built with Python and PyQt6. It is designed to stay visible at the side of your screen as a compact working list: quick to open, quick to capture, and quiet enough to leave on while you work.

The widget supports edge collapse, JSON persistence, markdown-style subtasks, due dates, bilingual text rendering, and a lightweight logbook for reviewing completed or scheduled work.

## Core Features

- **Quick Add**: Type a task into the composer and press `Ctrl+Enter` or click **Add Task**.
- **Markdown-style Subtasks**: Add checklist items inside task details using `- [ ] item`. Plain bullet lines like `- item` are also recognized as unchecked subtasks.
- **Independent Parent Completion**: Subtasks can be checked one by one without completing the parent task. The main task is completed only when you click its main checkbox.
- **Detail/Edit Modal**: Double-click any task to open a larger edit window for the headline, full details, subtasks, and due date.
- **Deadlines**: Assign an optional due date while adding or editing a task. Tasks with dates show a subtle `Due: May 10` tag in the main widget.
- **Calendar View**: The Logbook includes a simple month grid that plots active and completed tasks with due dates.
- **Current-Month Reset**: Calendar View opens on the current month each time you enter it.
- **Task Deletion**: Delete tasks from the main widget, archived task groups, or Calendar View.
- **Bilingual UI Font Stack**: The app uses `Segoe UI`, `Microsoft YaHei`, and a sans-serif fallback for clean English and Chinese rendering.
- **JSON Persistence**: Tasks, completion state, due dates, subtasks, and window geometry are saved in `data.json`.
- **Floating Mini-Bar Collapse**: Collapse the widget into a sleek horizontal mini-bar with the project title and a `[+]` expand control. The mini-bar is freely draggable and does not snap to screen edges.
- **Vertical Resize Handle**: Drag the slim bottom handle to make the widget taller or shorter while keeping the compact sidebar width.
- **System Tray Support**: Hide the widget to the tray without quitting the app.

## Project Structure

```text
.
|-- run_todo_widget.py
|-- launch_todo_widget.bat
|-- create_desktop_shortcut.ps1
|-- requirements.txt
|-- data.json
`-- todo_widget/
    |-- __init__.py
    |-- main_window.py
    |-- widgets.py
    |-- archive_window.py
    |-- models.py
    |-- storage.py
    `-- time_utils.py
```

### `run_todo_widget.py`

Small launcher script that imports and starts the application.

### `todo_widget/main_window.py`

Defines the main floating widget window. It owns the active task list, quick-add composer, system tray behavior, window persistence, drag handling, and the collapse/expand screen-edge snapping logic.

### `todo_widget/widgets.py`

Reusable PyQt6 UI components:

- `TaskComposer` for quick task entry.
- `TaskItemWidget` for rendering tasks, completion state, due tags, and markdown-style subtasks.
- `TaskEditDialog` for the double-click detail/edit modal.
- `SectionHeader` and `ExpandableSummary` for grouped list sections.

### `todo_widget/archive_window.py`

Defines the Logbook window. It contains the archive tab for older completed tasks and the Calendar View tab for due-date-based task review.

### `todo_widget/models.py`

Contains the `Task` dataclass and serialization helpers used by JSON persistence.

### `todo_widget/storage.py`

Handles loading and saving the app state to `data.json` using a safe temporary-file replacement flow.

### `todo_widget/time_utils.py`

Centralizes local time helpers, ISO parsing, relative time labels, and due-date formatting.

### `data.json`

Local state file for tasks and window geometry. This file is created and updated automatically.

## Prerequisites & Installation

Panoptical To-Do is intended for Windows.

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/).

2. Open PowerShell in the project folder:

```powershell
cd "D:\Documents\05_Project_Developments\little todo sidebar"
```

3. Create a virtual environment:

```powershell
python -m venv .venv
```

4. Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation scripts, allow scripts for the current user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then run the activation command again.

5. Install dependencies:

```powershell
pip install -r requirements.txt
```

The project uses:

- `PyQt6` for the desktop UI.
- `pywin32` for Windows desktop integration support.

## Usage & Launch

### Launch with the batch file

Double-click:

```text
launch_todo_widget.bat
```

This starts the app through the project virtual environment.

### Launch from PowerShell

From the project folder:

```powershell
.\.venv\Scripts\python.exe run_todo_widget.py
```

Or, if the virtual environment is already active:

```powershell
python run_todo_widget.py
```

## Everyday Use

- Type a task into the composer.
- Use the first line as the task headline.
- Add longer notes on following lines.
- Add subtasks with markdown checklist syntax:

```markdown
Acquire a visa
- [ ] I-20
- [ ] I-94
- [ ] Bank statement
- [ ] Residency proof
```

Plain bullets are also recognized as subtasks:

```markdown
Write 5 influencer studies
- Influencer 1
- Influencer 2
- Influencer 3
- Influencer 4
- Influencer 5
```

- Press `Ctrl+Enter` or click **Add Task**.
- Click sub-checkboxes to track progressive completion.
- Click the main checkbox only when the whole parent task is complete.
- Double-click a task to open the full edit modal.
- Click **Del** on a task card to remove it.
- Use the **Due** checkbox and date picker to assign a deadline.
- Open **Logbook** to review archived tasks and the Calendar View.
- Calendar View starts on the current month whenever it is opened.
- The Logbook opens centered on the main screen.
- Click the collapse button to shrink the widget into the floating mini-bar.
- Click the mini-bar or its `[+]` control to expand the widget from the mini-bar's current position.
- Drag the mini-bar to place it anywhere on any monitor.
- Drag the bottom resize strip to adjust the widget height.

## Desktop Shortcut

The helper script:

```powershell
.\create_desktop_shortcut.ps1
```

creates a Windows desktop shortcut that points to `launch_todo_widget.bat`. Use it after the virtual environment and dependencies are installed.

## Data & Privacy

Panoptical To-Do stores all task data locally in `data.json` inside the project folder. It does not require an account or external service.

## Development Notes

Run a syntax check with:

```powershell
.\.venv\Scripts\python.exe -m py_compile .\todo_widget\models.py .\todo_widget\time_utils.py .\todo_widget\widgets.py .\todo_widget\archive_window.py .\todo_widget\main_window.py
```

The app intentionally keeps its architecture small: one main window, one archive window, simple dataclass models, and JSON persistence. That makes it easy to adjust the workflow without turning the widget into a full project-management system.

from __future__ import annotations

from datetime import date, datetime


def now_local() -> datetime:
    return datetime.now().astimezone()


def to_iso(dt: datetime) -> str:
    return dt.astimezone().isoformat()


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def format_due_date(value: str | None) -> str:
    due = parse_date(value)
    if due is None:
        return ""
    return f"Due: {due.strftime('%b')} {due.day}"


def relative_time(value: str | None) -> str:
    dt = parse_iso(value)
    if dt is None:
        return "just now"

    delta = now_local() - dt.astimezone()
    seconds = max(int(delta.total_seconds()), 0)

    if seconds < 60:
        return "just now"
    if seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    if seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    days = seconds // 86400
    return f"{days} day{'s' if days != 1 else ''} ago"

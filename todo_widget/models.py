from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class Task:
    id: str
    raw_text: str
    headline: str
    details: str
    created_at: str
    completed_at: str | None = None
    due_date: str | None = None

    @property
    def is_completed(self) -> bool:
        return self.completed_at is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "raw_text": self.raw_text,
            "headline": self.headline,
            "details": self.details,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "due_date": self.due_date,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Task":
        return cls(
            id=str(payload.get("id", "")),
            raw_text=str(payload.get("raw_text", "")).strip(),
            headline=str(payload.get("headline", "")).strip(),
            details=str(payload.get("details", "")).strip(),
            created_at=str(payload.get("created_at", "")),
            completed_at=payload.get("completed_at"),
            due_date=payload.get("due_date"),
        )

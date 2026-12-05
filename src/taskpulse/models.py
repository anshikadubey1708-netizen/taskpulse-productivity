"""Domain models for tasks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any

from .errors import ValidationError
from .validators import parse_task_id, validate_task_payload


class _StringEnum(str, Enum):
    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return self.value

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"{type(self).__name__}.{self.name}"


class Category(_StringEnum):
    WORK = "Work"
    STUDY = "Study"
    PERSONAL = "Personal"
    HEALTH = "Health"
    FINANCE = "Finance"
    ERRANDS = "Errands"
    OTHER = "Other"


class Priority(_StringEnum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class Status(_StringEnum):
    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


@dataclass
class Task:
    """A single unit of work.

    ``priority`` is stored explicitly (the user can override it), while
    :meth:`priority_score` recomputes the live rule-based score from urgency,
    category, effort, progress and impact keywords.
    """

    id: str
    title: str
    description: str
    category: Category
    priority: Priority
    status: Status
    created_at: datetime
    due_date: date
    completed_at: datetime | None
    estimated_minutes: int
    actual_minutes: int | None
    tags: list[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self) -> None:
        self.id = parse_task_id(self.id)
        self.tags = list(self.tags)

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------
    @classmethod
    def create(
        cls,
        task_id: str,
        payload: dict[str, Any],
        *,
        reference_date: date,
    ) -> "Task":
        data = validate_task_payload(payload, reference_date=reference_date)
        return cls(
            id=parse_task_id(task_id),
            title=data["title"],
            description=data["description"],
            category=data["category"],
            priority=data["priority"],
            status=data["status"],
            created_at=data["created_at"],
            due_date=data["due_date"],
            completed_at=data["completed_at"],
            estimated_minutes=data["estimated_minutes"],
            actual_minutes=data["actual_minutes"],
            tags=data["tags"],
            notes=data["notes"],
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any], *, reference_date: date) -> "Task":
        if not isinstance(data, dict):
            raise ValidationError("Each stored task must be a JSON object.")
        if "id" not in data:
            raise ValidationError("Stored task is missing its id.")
        return cls.create(str(data["id"]), data, reference_date=reference_date)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(timespec="seconds"),
            "due_date": self.due_date.isoformat(),
            "completed_at": (
                self.completed_at.isoformat(timespec="seconds")
                if self.completed_at
                else None
            ),
            "estimated_minutes": self.estimated_minutes,
            "actual_minutes": self.actual_minutes,
            "tags": list(self.tags),
            "notes": self.notes,
        }

    # ------------------------------------------------------------------
    # Derived properties
    # ------------------------------------------------------------------
    def is_completed(self) -> bool:
        return self.status is Status.COMPLETED

    def is_open(self) -> bool:
        return self.status is not Status.COMPLETED

    def is_overdue(self, today: date) -> bool:
        return self.is_open() and self.due_date < today

    def is_due_today(self, today: date) -> bool:
        return self.is_open() and self.due_date == today

    def days_until_due(self, today: date) -> int:
        return (self.due_date - today).days

    def completion_days(self) -> float | None:
        if self.completed_at is None:
            return None
        seconds = (self.completed_at - self.created_at).total_seconds()
        return round(max(seconds, 0) / 86400, 2)

    def was_on_time(self) -> bool:
        if self.completed_at is None:
            return False
        return self.completed_at.date() <= self.due_date

    def priority_score(self, today: date) -> int:
        from .priority import assess_priority

        return assess_priority(self, today).score

    def priority_assessment(self, today: date):
        from .priority import assess_priority

        return assess_priority(self, today)

    def short(self) -> str:
        return f"{self.id} | {self.status.value:<11} | {self.priority.value:<8} | {self.title}"

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"{self.id}: {self.title} [{self.status.value}]"

"""Transparent, rule-based priority engine.

The score is intentionally explainable.  Each component can be printed in the
CLI (``taskpulse priority TSK-0007``) so the user can see *why* a task is
considered critical.  Rules are additive and capped at 100:

===============  =====================================================
Component        Points
===============  =====================================================
Urgency          3-40 based on days until the due date
Category impact  4-14 based on the life area
Effort           1-10 based on estimated minutes
Progress         +8 when work is already in progress
Impact keyword   +6 for words like deadline, exam, submit, client
Focus tag        +5 for tags like urgent, exam, deadline, client
===============  =====================================================

Bands: Critical >= 60, High >= 42, Medium >= 24, otherwise Low.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from .models import Category, Priority, Status, Task

CATEGORY_WEIGHTS: dict[Category, int] = {
    Category.WORK: 12,
    Category.STUDY: 12,
    Category.HEALTH: 14,
    Category.FINANCE: 13,
    Category.PERSONAL: 8,
    Category.ERRANDS: 5,
    Category.OTHER: 4,
}

IMPACT_KEYWORDS = (
    "deadline",
    "exam",
    "interview",
    "submit",
    "submission",
    "presentation",
    "client",
    "invoice",
    "bill",
    "urgent",
    "audit",
    "thesis",
)

IMPACT_TAGS = {
    "urgent",
    "critical",
    "deadline",
    "exam",
    "client",
    "interview",
    "submission",
    "bill",
}

URGENCY_BANDS: tuple[tuple[int, int], ...] = (
    (0, 34),     # due today
    (2, 28),     # 1-2 days
    (7, 20),     # 3-7 days
    (14, 12),    # 8-14 days
    (30, 6),     # 15-30 days
)


@dataclass(frozen=True)
class PriorityAssessment:
    score: int
    priority: Priority
    components: dict[str, int]
    reasons: list[str]

    def explain(self) -> str:
        lines = [f"Priority score: {self.score}/100 -> {self.priority.value}"]
        for name, value in self.components.items():
            if value:
                lines.append(f"  + {name}: {value}")
        lines.extend(f"  - {reason}" for reason in self.reasons)
        return "\n".join(lines)


def _urgency(days: int) -> tuple[int, str]:
    if days < 0:
        return 40, f"overdue by {abs(days)} day(s)"
    for threshold, points in URGENCY_BANDS:
        if days <= threshold:
            if days == 0:
                return points, "due today"
            return points, f"due in {days} day(s)"
    return 3, "no urgent deadline (more than 30 days)"


def _effort(minutes: int) -> tuple[int, str]:
    if minutes >= 180:
        return 10, f"large effort ({minutes} min)"
    if minutes >= 120:
        return 8, f"substantial effort ({minutes} min)"
    if minutes >= 60:
        return 5, f"moderate effort ({minutes} min)"
    if minutes >= 30:
        return 3, f"short effort ({minutes} min)"
    return 1, f"quick win ({minutes} min)"


def _impact_text(*values: Any) -> str:
    return " ".join(str(value) for value in values if value).lower()


def assess_priority(task: Task, today: date) -> PriorityAssessment:
    """Calculate the live priority score for a task."""

    urgency_points, urgency_reason = _urgency(task.days_until_due(today))
    category_points = CATEGORY_WEIGHTS.get(task.category, 4)
    effort_points, effort_reason = _effort(task.estimated_minutes)
    progress_points = 8 if task.status is Status.IN_PROGRESS else 0
    keyword_text = _impact_text(task.title, task.description)
    keyword_points = 6 if any(word in keyword_text for word in IMPACT_KEYWORDS) else 0
    tag_points = 5 if IMPACT_TAGS.intersection({tag.lower() for tag in task.tags}) else 0

    components = {
        "urgency": urgency_points,
        "category impact": category_points,
        "effort": effort_points,
        "in progress": progress_points,
        "impact keyword": keyword_points,
        "focus tag": tag_points,
    }
    score = max(0, min(100, sum(components.values())))
    reasons = [urgency_reason, f"{task.category.value} category", effort_reason]
    if progress_points:
        reasons.append("work already started")
    if keyword_points:
        reasons.append("impact keyword in title/description")
    if tag_points:
        reasons.append("focus tag attached")

    if score >= 60:
        priority = Priority.CRITICAL
    elif score >= 42:
        priority = Priority.HIGH
    elif score >= 24:
        priority = Priority.MEDIUM
    else:
        priority = Priority.LOW

    return PriorityAssessment(
        score=score,
        priority=priority,
        components=components,
        reasons=reasons,
    )


def recommend_priority(
    *,
    title: str,
    category: Category,
    due_date: date,
    estimated_minutes: int,
    status: Status = Status.PENDING,
    description: str = "",
    tags: list[str] | None = None,
    today: date,
) -> PriorityAssessment:
    """Assess a task that has not been constructed yet (used by ``add``)."""

    from .models import Task

    draft = Task(
        id="TSK-0000",
        title=title,
        description=description,
        category=category,
        priority=Priority.MEDIUM,
        status=status,
        created_at=datetime.now(),
        due_date=due_date,
        completed_at=None,
        estimated_minutes=estimated_minutes,
        actual_minutes=None,
        tags=list(tags or []),
        notes="",
    )
    return assess_priority(draft, today)

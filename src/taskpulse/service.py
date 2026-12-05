"""Service layer: task management operations for TaskPulse."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

from config.settings import AppPaths, today
from .errors import NotFoundError, ValidationError
from .models import Category, Priority, Status, Task
from .priority import assess_priority, recommend_priority
from .storage import TaskStore
from .validators import (
    clean_description,
    clean_notes,
    clean_title,
    parse_actual,
    parse_category,
    parse_date,
    parse_estimate,
    parse_priority,
    parse_status,
    parse_tags,
)


class TaskManager:
    """High-level operations used by the CLI and tests."""

    def __init__(self, paths: AppPaths | None = None):
        self.paths = (paths or AppPaths.default()).ensure()
        self.store = TaskStore(self.paths)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _now(self) -> datetime:
        return datetime.now().replace(microsecond=0)

    def _today(self):
        return today()

    def list_tasks(self) -> list[Task]:
        return self.store.load()

    def get_task(self, task_id: str) -> Task:
        needle = task_id.strip().upper()
        for task in self.list_tasks():
            if task.id == needle:
                return task
        raise NotFoundError(f"Task '{needle}' was not found.")

    def next_id(self, tasks: list[Task] | None = None) -> str:
        tasks = self.list_tasks() if tasks is None else tasks
        max_num = 0
        for task in tasks:
            try:
                max_num = max(max_num, int(task.id.split("-")[1]))
            except (IndexError, ValueError):
                continue
        return f"TSK-{max_num + 1:04d}"

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def add_task(self, payload: dict[str, Any]) -> Task:
        tasks = self.list_tasks()
        ref = self._today()
        task_id = payload.get("id") or self.next_id(tasks)

        # Build/normalise fields so we can auto-recommend priority when asked.
        title = clean_title(payload.get("title"))
        description = clean_description(payload.get("description"))
        category = parse_category(payload.get("category", "Other"))
        status = parse_status(payload.get("status", "Pending"))
        due_date = parse_date(payload.get("due_date"), reference=ref)
        estimated = parse_estimate(payload.get("estimated_minutes"))
        actual = parse_actual(payload.get("actual_minutes"))
        tags = parse_tags(payload.get("tags"))
        notes = clean_notes(payload.get("notes"))

        priority_raw = payload.get("priority")
        if priority_raw is None or (isinstance(priority_raw, str) and priority_raw.strip().lower() in {"", "auto", "recommend"}):
            assessment = recommend_priority(
                title=title,
                category=category,
                due_date=due_date,
                estimated_minutes=estimated,
                status=status,
                description=description,
                tags=tags,
                today=ref,
            )
            priority = assessment.priority
        else:
            priority = parse_priority(priority_raw)

        created_at = self._now()
        completed_at = self._now() if status == Status.COMPLETED else None
        if status == Status.COMPLETED and actual is None:
            actual = estimated

        task = Task.create(
            str(task_id),
            {
                "title": title,
                "description": description,
                "category": category,
                "priority": priority,
                "status": status,
                "created_at": created_at,
                "due_date": due_date,
                "completed_at": completed_at,
                "estimated_minutes": estimated,
                "actual_minutes": actual,
                "tags": tags,
                "notes": notes,
            },
            reference_date=ref,
        )

        if any(existing.id == task.id for existing in tasks):
            raise ValidationError(f"Task id {task.id} already exists.")
        tasks.append(task)
        self.store.save(tasks)
        return task

    def update_task(self, task_id: str, changes: dict[str, Any]) -> Task:
        tasks = self.list_tasks()
        ref = self._today()
        updated: Task | None = None
        new_tasks: list[Task] = []
        for task in tasks:
            if task.id != task_id.strip().upper():
                new_tasks.append(task)
                continue
            data = task.to_dict()
            # apply changes; ignore None values that mean "no change" from CLI
            for key, value in changes.items():
                if value is None:
                    continue
                if isinstance(value, str) and value.strip() == "" and key not in {"description", "notes", "tags"}:
                    continue
                data[key] = value

            # handle status transitions
            new_status = parse_status(data.get("status", task.status.value))
            if new_status == Status.COMPLETED and not data.get("completed_at"):
                data["completed_at"] = self._now().isoformat(timespec="seconds")
                if data.get("actual_minutes") in (None, ""):
                    data["actual_minutes"] = data.get("estimated_minutes", task.estimated_minutes)
            if new_status != Status.COMPLETED:
                data["completed_at"] = None

            # allow "auto" priority on update
            pr = data.get("priority")
            if isinstance(pr, str) and pr.strip().lower() in {"auto", "recommend"}:
                assessment = recommend_priority(
                    title=str(data.get("title", task.title)),
                    category=parse_category(data.get("category", task.category.value)),
                    due_date=parse_date(data.get("due_date"), reference=ref),
                    estimated_minutes=parse_estimate(data.get("estimated_minutes", task.estimated_minutes)),
                    status=new_status,
                    description=str(data.get("description") or ""),
                    tags=parse_tags(data.get("tags", task.tags)),
                    today=ref,
                )
                data["priority"] = assessment.priority.value

            updated = Task.create(task.id, data, reference_date=ref)
            new_tasks.append(updated)
        if updated is None:
            raise NotFoundError(f"Task '{task_id.strip().upper()}' was not found.")
        self.store.save(new_tasks)
        return updated

    def delete_task(self, task_id: str) -> Task:
        tasks = self.list_tasks()
        needle = task_id.strip().upper()
        kept: list[Task] = []
        removed: Task | None = None
        for task in tasks:
            if task.id == needle and removed is None:
                removed = task
            else:
                kept.append(task)
        if removed is None:
            raise NotFoundError(f"Task '{needle}' was not found.")
        self.store.save(kept)
        return removed

    def mark_complete(self, task_id: str, actual_minutes: int | None = None) -> Task:
        changes: dict[str, Any] = {"status": Status.COMPLETED.value}
        if actual_minutes is not None:
            changes["actual_minutes"] = actual_minutes
        return self.update_task(task_id, changes)

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------
    def search_tasks(
        self,
        *,
        keyword: str = "",
        category: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        due_before: str | None = None,
        due_after: str | None = None,
        overdue_only: bool = False,
        tag: str | None = None,
    ) -> list[Task]:
        tasks = self.list_tasks()
        ref = self._today()
        needle = keyword.strip().lower()

        cat = parse_category(category) if category else None
        st = parse_status(status) if status else None
        pr = parse_priority(priority) if priority else None
        before = parse_date(due_before, reference=ref) if due_before else None
        after = parse_date(due_after, reference=ref) if due_after else None
        tag_needle = tag.strip().lower() if tag else None

        results: list[Task] = []
        for task in tasks:
            haystack = " ".join(
                [task.id, task.title, task.description, task.notes, " ".join(task.tags)]
            ).lower()
            if needle and needle not in haystack:
                continue
            if cat and task.category != cat:
                continue
            if st and task.status != st:
                continue
            if pr and task.priority != pr:
                continue
            if before and task.due_date > before:
                continue
            if after and task.due_date < after:
                continue
            if overdue_only and not task.is_overdue(ref):
                continue
            if tag_needle and tag_needle not in {t.lower() for t in task.tags}:
                continue
            results.append(task)
        return results

    def display_tasks(self, tasks: list[Task] | None = None) -> str:
        tasks = self.list_tasks() if tasks is None else tasks
        if not tasks:
            return "No tasks found."
        ref = self._today()
        lines = [
            f"{'ID':<9} {'Status':<12} {'Priority':<9} {'Due':<12} {'Category':<10} {'Title'}",
            "-" * 96,
        ]
        for task in tasks:
            flag = "!" if task.is_overdue(ref) else " "
            lines.append(
                f"{task.id:<9} {task.status.value:<12} {task.priority.value:<9} "
                f"{task.due_date.isoformat():<12} {task.category.value:<10} {flag}{task.title}"
            )
        lines.append("-" * 96)
        lines.append(f"Total: {len(tasks)} task(s)")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Storage helpers
    # ------------------------------------------------------------------
    def export_csv(self, path: Path | None = None) -> Path:
        return self.store.export_csv(path)

    def import_csv(self, path: Path, *, replace: bool = False) -> list[Task]:
        return self.store.import_csv(path, replace=replace)

    def summary_counts(self) -> dict[str, int]:
        tasks = self.list_tasks()
        ref = self._today()
        return {
            "total": len(tasks),
            "completed": sum(1 for t in tasks if t.status == Status.COMPLETED),
            "pending": sum(1 for t in tasks if t.status == Status.PENDING),
            "in_progress": sum(1 for t in tasks if t.status == Status.IN_PROGRESS),
            "overdue": sum(1 for t in tasks if t.is_overdue(ref)),
        }

    def priority_report(self, task_id: str) -> str:
        task = self.get_task(task_id)
        assessment = assess_priority(task, self._today())
        return f"{task.short()}\n{assessment.explain()}"

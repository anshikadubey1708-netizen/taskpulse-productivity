"""JSON/CSV storage for TaskPulse.

JSON is the canonical store (preserves types/structure). CSV is kept in sync
for the capstone requirement and easy spreadsheet viewing.
"""

from __future__ import annotations

import csv
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from config.settings import AppPaths, today
from .errors import StorageError, ValidationError
from .models import Task


CSV_FIELDS = [
    "id",
    "title",
    "description",
    "category",
    "priority",
    "status",
    "created_at",
    "due_date",
    "completed_at",
    "estimated_minutes",
    "actual_minutes",
    "tags",
    "notes",
]


class TaskStore:
    """Persist tasks to JSON and mirror them to CSV."""

    def __init__(self, paths: AppPaths | None = None):
        self.paths = (paths or AppPaths.default()).ensure()

    # ------------------------------------------------------------------
    # JSON
    # ------------------------------------------------------------------
    def load(self) -> list[Task]:
        path = self.paths.json_path
        if not path.exists():
            self.save([])
            return []
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            backup = self._backup_corrupt(path)
            raise StorageError(
                f"Tasks file is corrupted ({exc.msg} at line {exc.lineno}). "
                f"A backup was saved to {backup.name}. Fix or delete the file to continue."
            ) from exc
        except OSError as exc:
            raise StorageError(f"Could not read tasks file: {exc}") from exc

        if not isinstance(raw, list):
            raise StorageError("Tasks file must contain a JSON list of task objects.")

        tasks: list[Task] = []
        errors: list[str] = []
        ref = today()
        for index, item in enumerate(raw, start=1):
            try:
                tasks.append(Task.from_dict(item, reference_date=ref))
            except ValidationError as exc:
                errors.append(f"record {index}: {exc}")
        if errors:
            preview = "; ".join(errors[:5])
            more = "" if len(errors) <= 5 else f" (+{len(errors) - 5} more)"
            raise StorageError(f"Invalid task data in {path.name}: {preview}{more}")
        return sorted(tasks, key=lambda t: t.id)

    def save(self, tasks: list[Task]) -> None:
        payload = [task.to_dict() for task in sorted(tasks, key=lambda t: t.id)]
        self._atomic_write_json(self.paths.json_path, payload)
        self.save_csv(tasks)

    def _atomic_write_json(self, path: Path, payload: Any) -> None:
        tmp = path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            tmp.replace(path)
        except OSError as exc:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            raise StorageError(f"Could not save tasks file: {exc}") from exc

    def _backup_corrupt(self, path: Path) -> Path:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"tasks.corrupt-{stamp}.json")
        try:
            shutil.copy2(path, backup)
        except OSError:
            backup = path
        return backup

    # ------------------------------------------------------------------
    # CSV mirror
    # ------------------------------------------------------------------
    def save_csv(self, tasks: list[Task], path: Path | None = None) -> Path:
        target = path or self.paths.csv_path
        tmp = target.with_suffix(".tmp")
        try:
            with tmp.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
                writer.writeheader()
                for task in sorted(tasks, key=lambda t: t.id):
                    row = task.to_dict()
                    row["tags"] = ", ".join(row.get("tags") or [])
                    writer.writerow(row)
            tmp.replace(target)
        except OSError as exc:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            raise StorageError(f"Could not save CSV file: {exc}") from exc
        return target

    def load_csv(self, path: Path | None = None) -> list[Task]:
        source = path or self.paths.csv_path
        if not source.exists():
            raise StorageError(f"CSV file not found: {source}")
        try:
            with source.open("r", newline="", encoding="utf-8-sig") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
        except OSError as exc:
            raise StorageError(f"Could not read CSV file: {exc}") from exc
        except csv.Error as exc:
            raise StorageError(f"Could not parse CSV file: {exc}") from exc

        tasks: list[Task] = []
        errors: list[str] = []
        ref = today()
        for index, row in enumerate(rows, start=2):
            try:
                cleaned = {k: (v if v != "" else None) for k, v in row.items()}
                # tags come as comma-separated text in CSV
                if isinstance(cleaned.get("tags"), str):
                    cleaned["tags"] = [t for t in cleaned["tags"].split(",") if t.strip()]
                # actual_minutes empty string -> None
                if cleaned.get("actual_minutes") in (None, ""):
                    cleaned["actual_minutes"] = None
                if cleaned.get("completed_at") in (None, ""):
                    cleaned["completed_at"] = None
                tasks.append(Task.from_dict(cleaned, reference_date=ref))
            except ValidationError as exc:
                errors.append(f"line {index}: {exc}")
        if errors:
            preview = "; ".join(errors[:5])
            more = "" if len(errors) <= 5 else f" (+{len(errors) - 5} more)"
            raise StorageError(f"Invalid CSV data: {preview}{more}")
        return sorted(tasks, key=lambda t: t.id)

    def import_csv(self, path: Path, *, replace: bool = False) -> list[Task]:
        imported = self.load_csv(path)
        if replace:
            self.save(imported)
            return imported
        existing = {t.id for t in self.load()}
        merged = self.load()
        for task in imported:
            if task.id in existing:
                raise StorageError(
                    f"Import conflict: task {task.id} already exists. "
                    "Use replace mode or remove the conflicting id."
                )
            merged.append(task)
            existing.add(task.id)
        self.save(merged)
        return merged

    def export_csv(self, path: Path | None = None) -> Path:
        return self.save_csv(self.load(), path=path)

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import AppPaths
from taskpulse.errors import NotFoundError, ValidationError
from taskpulse.service import TaskManager


def manager(tmp_path: Path) -> TaskManager:
    return TaskManager(AppPaths(root=tmp_path).ensure())


def sample_payload(**overrides):
    base = dict(
        title="Complete assignment",
        description="Finish math assignment",
        category="Study",
        priority="High",
        status="Pending",
        due_date="2026-05-20",
        estimated_minutes=60,
        actual_minutes=None,
        tags="study,math",
        notes="",
    )
    base.update(overrides)
    return base


def test_add_list_get_update_delete(tmp_path: Path):
    m = manager(tmp_path)
    task = m.add_task(sample_payload())
    assert task.id == "TSK-0001"
    assert len(m.list_tasks()) == 1

    fetched = m.get_task("tsk-0001")
    assert fetched.title == "Complete assignment"

    updated = m.update_task("TSK-0001", {"title": "Complete math assignment", "status": "In Progress"})
    assert updated.title == "Complete math assignment"
    assert updated.status.value == "In Progress"

    removed = m.delete_task("TSK-0001")
    assert removed.id == "TSK-0001"
    assert m.list_tasks() == []


def test_mark_complete_sets_completed(tmp_path: Path):
    m = manager(tmp_path)
    task = m.add_task(sample_payload())
    done = m.mark_complete(task.id, actual_minutes=45)
    assert done.status.value == "Completed"
    assert done.actual_minutes == 45
    assert done.completed_at is not None


def test_search_filters(tmp_path: Path):
    m = manager(tmp_path)
    m.add_task(sample_payload(title="Study pandas", category="Study", tags="python"))
    m.add_task(sample_payload(title="Pay bill", category="Finance", tags="bill", due_date="2026-05-01"))
    m.add_task(sample_payload(title="Gym", category="Health", tags="fitness"))

    assert len(m.search_tasks(keyword="pandas")) == 1
    assert len(m.search_tasks(category="Finance")) == 1
    assert len(m.search_tasks(tag="fitness")) == 1
    assert len(m.search_tasks(status="Pending")) == 3


def test_delete_missing_raises(tmp_path: Path):
    m = manager(tmp_path)
    with pytest.raises(NotFoundError):
        m.delete_task("TSK-9999")


def test_invalid_add_raises(tmp_path: Path):
    m = manager(tmp_path)
    with pytest.raises(ValidationError):
        m.add_task(sample_payload(title="Hi"))


def test_auto_priority_assigns_value(tmp_path: Path):
    m = manager(tmp_path)
    task = m.add_task(sample_payload(priority="auto", due_date="2026-05-01", category="Work", title="Urgent client submission deadline"))
    assert task.priority.value in {"High", "Critical", "Medium", "Low"}


def test_import_export_csv(tmp_path: Path):
    m = manager(tmp_path)
    m.add_task(sample_payload())
    export = tmp_path / "out.csv"
    path = m.export_csv(export)
    assert path.exists()

    m2 = manager(tmp_path / "new")
    imported = m2.import_csv(path, replace=True)
    assert len(imported) == 1

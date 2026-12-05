from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import AppPaths
from taskpulse.errors import StorageError
from taskpulse.models import Task
from taskpulse.storage import TaskStore


def make_task(task_id="TSK-0001", **overrides):
    from datetime import date, datetime
    base = dict(
        id=task_id,
        title="Sample task",
        description="desc",
        category="Study",
        priority="Medium",
        status="Pending",
        created_at=datetime(2026, 5, 1, 9, 0, 0),
        due_date=date(2026, 5, 10),
        completed_at=None,
        estimated_minutes=30,
        actual_minutes=None,
        tags=["sample"],
        notes="",
    )
    base.update(overrides)
    return Task.create(base["id"], base, reference_date=date(2026, 5, 1))


def test_save_and_load_round_trip(tmp_path: Path):
    paths = AppPaths(root=tmp_path).ensure()
    store = TaskStore(paths)
    tasks = [make_task("TSK-0002"), make_task("TSK-0001")]
    store.save(tasks)

    loaded = store.load()
    assert [t.id for t in loaded] == ["TSK-0001", "TSK-0002"]
    assert paths.csv_path.exists()
    assert paths.json_path.exists()


def test_load_missing_file_returns_empty(tmp_path: Path):
    store = TaskStore(AppPaths(root=tmp_path).ensure())
    assert store.load() == []
    assert store.paths.json_path.exists()


def test_corrupt_json_raises_storage_error(tmp_path: Path):
    paths = AppPaths(root=tmp_path).ensure()
    paths.json_path.write_text("{bad json", encoding="utf-8")
    store = TaskStore(paths)
    with pytest.raises(StorageError) as exc:
        store.load()
    assert "corrupted" in str(exc.value).lower()
    backups = list(paths.data_dir.glob("tasks.corrupt-*.json"))
    assert len(backups) == 1


def test_csv_export_and_import(tmp_path: Path):
    paths = AppPaths(root=tmp_path).ensure()
    store = TaskStore(paths)
    store.save([make_task("TSK-0001")])

    export_path = tmp_path / "export.csv"
    store.export_csv(export_path)
    assert export_path.exists()

    # import into fresh store
    paths2 = AppPaths(root=tmp_path / "other").ensure()
    store2 = TaskStore(paths2)
    imported = store2.import_csv(export_path, replace=True)
    assert len(imported) == 1
    assert imported[0].id == "TSK-0001"


def test_import_conflict_without_replace(tmp_path: Path):
    paths = AppPaths(root=tmp_path).ensure()
    store = TaskStore(paths)
    store.save([make_task("TSK-0001")])
    export_path = tmp_path / "export.csv"
    store.export_csv(export_path)
    with pytest.raises(StorageError):
        store.import_csv(export_path, replace=False)

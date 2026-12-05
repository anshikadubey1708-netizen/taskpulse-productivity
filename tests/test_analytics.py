from __future__ import annotations

from datetime import date, datetime, timedelta

from taskpulse.analytics import build_report, tasks_to_frame
from taskpulse.models import Task


def make_task(task_id, **overrides):
    ref = date(2026, 5, 10)
    now = datetime(2026, 5, 10, 9, 0, 0)
    base = dict(
        id=task_id,
        title="Task",
        description="",
        category="Study",
        priority="Medium",
        status="Pending",
        created_at=now - timedelta(days=3),
        due_date=ref + timedelta(days=1),
        completed_at=None,
        estimated_minutes=60,
        actual_minutes=None,
        tags=[],
        notes="",
    )
    base.update(overrides)
    return Task.create(base["id"], base, reference_date=ref)


def test_tasks_to_frame_and_metrics():
    ref = date(2026, 5, 10)
    tasks = [
        make_task("TSK-0001", status="Completed", completed_at=datetime(2026, 5, 9, 10, 0, 0), actual_minutes=50, due_date=date(2026, 5, 10)),
        make_task("TSK-0002", status="Pending", due_date=date(2026, 5, 1)),  # overdue relative to ref
        make_task("TSK-0003", status="In Progress", category="Work"),
    ]
    df = tasks_to_frame(tasks, reference_date=ref)
    assert len(df) == 3

    report = build_report(tasks, reference_date=ref)
    m = report.metrics
    assert m["total_tasks"] == 3
    assert m["completed_tasks"] == 1
    assert m["pending_tasks"] == 1
    assert m["in_progress_tasks"] == 1
    assert m["overdue_tasks"] == 1
    assert m["completion_rate_pct"] == 33.33
    assert not report.by_category.empty
    assert not report.by_status.empty


def test_empty_report():
    report = build_report([], reference_date=date(2026, 5, 10))
    assert report.metrics["total_tasks"] == 0
    assert report.metrics["completion_rate_pct"] == 0.0
    assert report.by_category.empty

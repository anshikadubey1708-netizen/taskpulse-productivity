"""Pandas-based productivity analysis for TaskPulse."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, date
from pathlib import Path
from typing import Any

import pandas as pd

from config.settings import AppPaths, today as _today
from .models import Status, Task


@dataclass
class ProductivityReport:
    metrics: dict[str, Any]
    by_category: pd.DataFrame
    by_priority: pd.DataFrame
    by_status: pd.DataFrame
    weekly_trend: pd.DataFrame
    estimated_vs_actual: pd.DataFrame


def tasks_to_frame(tasks: list[Task], *, reference_date: date | None = None) -> pd.DataFrame:
    rows = []
    ref = reference_date or _today()
    for task in tasks:
        rows.append(
            {
                "id": task.id,
                "title": task.title,
                "category": task.category.value,
                "priority": task.priority.value,
                "status": task.status.value,
                "created_at": task.created_at,
                "due_date": task.due_date.isoformat(),
                "completed_at": task.completed_at,
                "estimated_minutes": task.estimated_minutes,
                "actual_minutes": task.actual_minutes if task.actual_minutes is not None else 0,
                "has_actual": task.actual_minutes is not None,
                "is_completed": task.is_completed(),
                "is_overdue": task.is_overdue(ref),
                "on_time": task.was_on_time(),
                "completion_days": task.completion_days(),
                "priority_score": task.priority_score(ref),
                "tag_count": len(task.tags),
            }
        )
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(
            columns=[
                "id","title","category","priority","status","created_at","due_date","completed_at",
                "estimated_minutes","actual_minutes","has_actual","is_completed","is_overdue","on_time",
                "completion_days","priority_score","tag_count",
            ]
        )
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["due_date"] = pd.to_datetime(df["due_date"])
    df["completed_at"] = pd.to_datetime(df["completed_at"])
    return df


def build_report(tasks: list[Task], *, reference_date: date | None = None) -> ProductivityReport:
    df = tasks_to_frame(tasks, reference_date=reference_date)
    total = len(df)
    completed = int(df["is_completed"].sum()) if total else 0
    pending = int((df["status"] == Status.PENDING.value).sum()) if total else 0
    in_progress = int((df["status"] == Status.IN_PROGRESS.value).sum()) if total else 0
    overdue = int(df["is_overdue"].sum()) if total else 0
    completion_rate = round((completed / total) * 100, 2) if total else 0.0

    completed_df = df[df["is_completed"]].copy() if total else df.copy()
    on_time_rate = round((completed_df["on_time"].mean() * 100), 2) if not completed_df.empty else 0.0
    avg_completion_days = round(float(completed_df["completion_days"].mean()), 2) if not completed_df.empty else 0.0

    actual_df = completed_df[completed_df["has_actual"]] if not completed_df.empty else completed_df
    total_estimated = int(df["estimated_minutes"].sum()) if total else 0
    total_actual = int(actual_df["actual_minutes"].sum()) if not actual_df.empty else 0
    avg_estimated = round(float(df["estimated_minutes"].mean()), 2) if total else 0.0
    avg_actual = round(float(actual_df["actual_minutes"].mean()), 2) if not actual_df.empty else 0.0
    estimation_accuracy = round((total_estimated / total_actual) * 100, 2) if total_actual else 0.0

    score = 0.0
    if total:
        score = (
            (completion_rate * 0.45)
            + (on_time_rate * 0.35)
            + (max(0.0, 100.0 - (overdue / total * 100)) * 0.20)
        )
    productivity_score = round(score, 2)

    metrics = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "reference_date": (reference_date or _today()).isoformat(),
        "total_tasks": total,
        "completed_tasks": completed,
        "pending_tasks": pending,
        "in_progress_tasks": in_progress,
        "overdue_tasks": overdue,
        "completion_rate_pct": completion_rate,
        "on_time_completion_rate_pct": on_time_rate,
        "average_completion_days": avg_completion_days,
        "total_estimated_minutes": total_estimated,
        "total_actual_minutes": total_actual,
        "average_estimated_minutes": avg_estimated,
        "average_actual_minutes_completed": avg_actual,
        "estimation_accuracy_pct": estimation_accuracy,
        "productivity_score": productivity_score,
    }

    by_category = _group_summary(df, "category")
    by_priority = _group_summary(df, "priority")
    by_status = _group_summary(df, "status")
    weekly_trend = _weekly_trend(df)
    estimated_vs_actual = _estimated_vs_actual(df)

    return ProductivityReport(
        metrics=metrics,
        by_category=by_category,
        by_priority=by_priority,
        by_status=by_status,
        weekly_trend=weekly_trend,
        estimated_vs_actual=estimated_vs_actual,
    )


def _group_summary(df: pd.DataFrame, column: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[column, "total", "completed", "overdue", "completion_rate_pct"])
    grouped = (
        df.groupby(column, dropna=False)
        .agg(
            total=("id", "count"),
            completed=("is_completed", "sum"),
            overdue=("is_overdue", "sum"),
            estimated_minutes=("estimated_minutes", "sum"),
            actual_minutes=("actual_minutes", "sum"),
        )
        .reset_index()
    )
    grouped["completed"] = grouped["completed"].astype(int)
    grouped["overdue"] = grouped["overdue"].astype(int)
    grouped["completion_rate_pct"] = ((grouped["completed"] / grouped["total"]) * 100).round(2)
    return grouped.sort_values(["total", column], ascending=[False, True]).reset_index(drop=True)


def _weekly_trend(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["week", "completed", "created"])
    completed = df[df["completed_at"].notna()].copy()
    created = df.copy()
    completed["week"] = completed["completed_at"].dt.to_period("W").astype(str)
    created["week"] = created["created_at"].dt.to_period("W").astype(str)
    comp = completed.groupby("week").size().rename("completed")
    crea = created.groupby("week").size().rename("created")
    trend = pd.concat([crea, comp], axis=1).fillna(0).astype(int).reset_index()
    return trend.sort_values("week").reset_index(drop=True)


def _estimated_vs_actual(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["category", "estimated_minutes", "actual_minutes"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    done = df[df["is_completed"]].copy()
    if done.empty:
        return pd.DataFrame(columns=cols)
    grouped = (
        done.groupby("category")
        .agg(estimated_minutes=("estimated_minutes", "sum"), actual_minutes=("actual_minutes", "sum"))
        .reset_index()
        .sort_values("category")
    )
    grouped["actual_minutes"] = grouped["actual_minutes"].astype(int)
    grouped["estimated_minutes"] = grouped["estimated_minutes"].astype(int)
    return grouped


def save_report(report: ProductivityReport, paths: AppPaths | None = None) -> dict[str, Path]:
    paths = (paths or AppPaths.default()).ensure()
    written: dict[str, Path] = {}

    metrics_path = paths.summaries_dir / "productivity_metrics.json"
    metrics_path.write_text(pd.Series(report.metrics).to_json(indent=2), encoding="utf-8")
    written["metrics_json"] = metrics_path

    outputs = {
        "by_category": report.by_category,
        "by_priority": report.by_priority,
        "by_status": report.by_status,
        "weekly_trend": report.weekly_trend,
        "estimated_vs_actual": report.estimated_vs_actual,
    }
    for name, frame in outputs.items():
        path = paths.summaries_dir / f"{name}.csv"
        frame.to_csv(path, index=False)
        written[name] = path

    m = report.metrics
    lines = [
        "TASKPULSE PRODUCTIVITY SUMMARY",
        "=" * 40,
        f"Generated at: {m['generated_at']}",
        f"Reference date: {m['reference_date']}",
        f"Total tasks: {m['total_tasks']}",
        f"Completed: {m['completed_tasks']} | In Progress: {m['in_progress_tasks']} | Pending: {m['pending_tasks']}",
        f"Overdue: {m['overdue_tasks']}",
        f"Completion rate: {m['completion_rate_pct']}%",
        f"On-time completion rate: {m['on_time_completion_rate_pct']}%",
        f"Average completion time: {m['average_completion_days']} day(s)",
        f"Estimated minutes (total): {m['total_estimated_minutes']}",
        f"Actual minutes (completed, total): {m['total_actual_minutes']}",
        f"Estimation accuracy: {m['estimation_accuracy_pct']}%",
        f"Productivity score: {m['productivity_score']}/100",
    ]
    summary_path = paths.summaries_dir / "summary.txt"
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    written["summary_text"] = summary_path
    return written


def format_metrics(metrics: dict[str, Any]) -> str:
    return "\n".join(
        [
            "Productivity Metrics",
            "-" * 40,
            f"Total tasks:             {metrics['total_tasks']}",
            f"Completed:               {metrics['completed_tasks']}",
            f"In progress:             {metrics['in_progress_tasks']}",
            f"Pending:                 {metrics['pending_tasks']}",
            f"Overdue:                 {metrics['overdue_tasks']}",
            f"Completion rate:         {metrics['completion_rate_pct']}%",
            f"On-time completion:      {metrics['on_time_completion_rate_pct']}%",
            f"Avg completion days:     {metrics['average_completion_days']}",
            f"Total estimated minutes: {metrics['total_estimated_minutes']}",
            f"Total actual minutes:    {metrics['total_actual_minutes']}",
            f"Estimation accuracy:     {metrics['estimation_accuracy_pct']}%",
            f"Productivity score:      {metrics['productivity_score']}/100",
        ]
    )

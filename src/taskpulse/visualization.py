"""Chart generation for TaskPulse (matplotlib)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless / script-friendly
import matplotlib.pyplot as plt  # noqa: E402

from config.settings import AppPaths
from .analytics import ProductivityReport


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def generate_charts(report: ProductivityReport, paths: AppPaths | None = None) -> dict[str, Path]:
    paths = (paths or AppPaths.default()).ensure()
    out: dict[str, Path] = {}
    fig_dir = paths.figures_dir

    # 1. Tasks by status
    status_df = report.by_status
    fig, ax = plt.subplots(figsize=(7, 4))
    if status_df.empty:
        ax.text(0.5, 0.5, "No task data available", ha="center", va="center")
        ax.axis("off")
    else:
        ax.bar(status_df["status"], status_df["total"], color=["#f59e0b", "#3b82f6", "#10b981"][: len(status_df)])
        ax.set_title("Tasks by Status")
        ax.set_xlabel("Status")
        ax.set_ylabel("Number of Tasks")
        for i, v in enumerate(status_df["total"]):
            ax.text(i, v + 0.05, str(int(v)), ha="center", va="bottom", fontsize=9)
    out["status_chart"] = _save(fig, fig_dir / "tasks_by_status.png")

    # 2. Tasks by category
    cat_df = report.by_category
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if cat_df.empty:
        ax.text(0.5, 0.5, "No task data available", ha="center", va="center")
        ax.axis("off")
    else:
        ax.bar(cat_df["category"], cat_df["total"], color="#6366f1")
        ax.set_title("Tasks by Category")
        ax.set_xlabel("Category")
        ax.set_ylabel("Number of Tasks")
        ax.tick_params(axis="x", rotation=20)
        for i, v in enumerate(cat_df["total"]):
            ax.text(i, v + 0.05, str(int(v)), ha="center", va="bottom", fontsize=9)
    out["category_chart"] = _save(fig, fig_dir / "tasks_by_category.png")

    # 3. Weekly completion trend
    trend = report.weekly_trend
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if trend.empty:
        ax.text(0.5, 0.5, "No task data available", ha="center", va="center")
        ax.axis("off")
    else:
        ax.plot(trend["week"], trend["created"], marker="o", label="Created", color="#3b82f6")
        ax.plot(trend["week"], trend["completed"], marker="o", label="Completed", color="#10b981")
        ax.set_title("Weekly Task Trend")
        ax.set_xlabel("Week")
        ax.set_ylabel("Number of Tasks")
        ax.tick_params(axis="x", rotation=30)
        ax.legend()
        ax.grid(True, alpha=0.25)
    out["weekly_trend_chart"] = _save(fig, fig_dir / "weekly_completion_trend.png")

    # 4. Estimated vs actual by category
    eva = report.estimated_vs_actual
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if eva.empty:
        ax.text(0.5, 0.5, "No completed task data available", ha="center", va="center")
        ax.axis("off")
    else:
        x = range(len(eva["category"]))
        width = 0.38
        ax.bar([i - width / 2 for i in x], eva["estimated_minutes"], width=width, label="Estimated", color="#60a5fa")
        ax.bar([i + width / 2 for i in x], eva["actual_minutes"], width=width, label="Actual", color="#f97316")
        ax.set_title("Estimated vs Actual Minutes (Completed Tasks)")
        ax.set_xlabel("Category")
        ax.set_ylabel("Minutes")
        ax.set_xticks(list(x))
        ax.set_xticklabels(eva["category"], rotation=20)
        ax.legend()
    out["estimated_vs_actual_chart"] = _save(fig, fig_dir / "estimated_vs_actual.png")

    # 5. Completion by priority
    pri = report.by_priority
    fig, ax = plt.subplots(figsize=(7, 4.5))
    if pri.empty:
        ax.text(0.5, 0.5, "No task data available", ha="center", va="center")
        ax.axis("off")
    else:
        x = range(len(pri["priority"]))
        ax.bar(x, pri["total"], label="Total", color="#94a3b8")
        ax.bar(x, pri["completed"], label="Completed", color="#10b981")
        ax.set_title("Completion by Priority")
        ax.set_xlabel("Priority")
        ax.set_ylabel("Number of Tasks")
        ax.set_xticks(list(x))
        ax.set_xticklabels(pri["priority"])
        ax.legend()
    out["priority_chart"] = _save(fig, fig_dir / "completion_by_priority.png")

    return out

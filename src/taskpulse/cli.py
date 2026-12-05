"""Command-line interface for TaskPulse."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from config.settings import APP_NAME, APP_TAGLINE, APP_VERSION, CATEGORIES, PRIORITIES, STATUSES, AppPaths
from .analytics import build_report, format_metrics, save_report
from .errors import TaskPulseError
from .service import TaskManager
from .visualization import generate_charts


def _prompt(label: str, default: str | None = None, allow_blank: bool = False) -> str:
    suffix = f" [{default}]" if default not in (None, "") else ""
    while True:
        value = input(f"{label}{suffix}: ").strip()
        if not value and default not in (None, ""):
            return str(default)
        if value or allow_blank:
            return value
        print("This field is required.")


def _print_header() -> None:
    print("=" * 72)
    print(f"{APP_NAME} v{APP_VERSION} - {APP_TAGLINE}")
    print("=" * 72)


def _print_menu() -> None:
    print("\nMenu")
    print("1. Add task")
    print("2. View tasks")
    print("3. Update task")
    print("4. Delete task")
    print("5. Mark task complete")
    print("6. Search / filter tasks")
    print("7. Productivity analysis & charts")
    print("8. Export CSV")
    print("9. Import CSV")
    print("10. Priority explanation")
    print("0. Exit")


def handle_add(manager: TaskManager) -> None:
    print("\nAdd New Task (leave priority blank for auto recommendation)")
    payload = {
        "title": _prompt("Title"),
        "description": _prompt("Description", allow_blank=True),
        "category": _prompt(f"Category ({'/'.join(CATEGORIES)})", default="Other"),
        "priority": _prompt(f"Priority ({'/'.join(PRIORITIES)}/auto)", default="auto"),
        "status": _prompt(f"Status ({'/'.join(STATUSES)})", default="Pending"),
        "due_date": _prompt("Due date (YYYY-MM-DD, today, tomorrow, +N)", default="tomorrow"),
        "estimated_minutes": _prompt("Estimated minutes", default="30"),
        "actual_minutes": _prompt("Actual minutes (blank if not done)", allow_blank=True) or None,
        "tags": _prompt("Tags (comma-separated)", allow_blank=True),
        "notes": _prompt("Notes", allow_blank=True),
    }
    task = manager.add_task(payload)
    print(f"\nCreated: {task.short()}")
    print(manager.priority_report(task.id))


def handle_view(manager: TaskManager) -> None:
    tasks = manager.list_tasks()
    print()
    print(manager.display_tasks(tasks))
    counts = manager.summary_counts()
    print(
        f"Summary: {counts['completed']} completed, {counts['in_progress']} in progress, "
        f"{counts['pending']} pending, {counts['overdue']} overdue."
    )


def handle_update(manager: TaskManager) -> None:
    task_id = _prompt("Task ID to update (e.g. TSK-0001)").upper()
    task = manager.get_task(task_id)
    print(f"Current: {task.short()}")
    print("Leave a field blank to keep the current value.")
    changes = {
        "title": _prompt("Title", default=task.title),
        "description": _prompt("Description", default=task.description, allow_blank=True),
        "category": _prompt("Category", default=task.category.value),
        "priority": _prompt("Priority (or auto)", default=task.priority.value),
        "status": _prompt("Status", default=task.status.value),
        "due_date": _prompt("Due date", default=task.due_date.isoformat()),
        "estimated_minutes": _prompt("Estimated minutes", default=str(task.estimated_minutes)),
        "actual_minutes": _prompt("Actual minutes", default="" if task.actual_minutes is None else str(task.actual_minutes), allow_blank=True) or None,
        "tags": _prompt("Tags (comma-separated)", default=", ".join(task.tags), allow_blank=True),
        "notes": _prompt("Notes", default=task.notes, allow_blank=True),
    }
    updated = manager.update_task(task_id, changes)
    print(f"Updated: {updated.short()}")


def handle_delete(manager: TaskManager) -> None:
    task_id = _prompt("Task ID to delete").upper()
    task = manager.get_task(task_id)
    confirm = _prompt(f"Delete '{task.title}'? (yes/no)", default="no")
    if confirm.lower() not in {"y", "yes"}:
        print("Delete cancelled.")
        return
    removed = manager.delete_task(task_id)
    print(f"Deleted: {removed.id} - {removed.title}")


def handle_complete(manager: TaskManager) -> None:
    task_id = _prompt("Task ID to mark complete").upper()
    actual = _prompt("Actual minutes spent (blank to use estimate)", allow_blank=True)
    actual_minutes = int(actual) if actual.strip() else None
    task = manager.mark_complete(task_id, actual_minutes=actual_minutes)
    print(f"Completed: {task.short()}")
    if task.completed_at:
        print(f"Completed at: {task.completed_at.isoformat(timespec='seconds')}")


def handle_search(manager: TaskManager) -> None:
    print("\nSearch / Filter (leave blank to skip a filter)")
    results = manager.search_tasks(
        keyword=_prompt("Keyword", allow_blank=True),
        category=_prompt("Category", allow_blank=True) or None,
        status=_prompt("Status", allow_blank=True) or None,
        priority=_prompt("Priority", allow_blank=True) or None,
        due_before=_prompt("Due before (YYYY-MM-DD)", allow_blank=True) or None,
        due_after=_prompt("Due after (YYYY-MM-DD)", allow_blank=True) or None,
        overdue_only=_prompt("Overdue only? (yes/no)", default="no").lower() in {"y", "yes"},
        tag=_prompt("Tag", allow_blank=True) or None,
    )
    print()
    print(manager.display_tasks(results))


def handle_analysis(manager: TaskManager) -> None:
    tasks = manager.list_tasks()
    report = build_report(tasks)
    print()
    print(format_metrics(report.metrics))
    saved = save_report(report, manager.paths)
    charts = generate_charts(report, manager.paths)
    print("\nSaved summaries:")
    for name, path in saved.items():
        print(f"- {name}: {path}")
    print("\nSaved charts:")
    for name, path in charts.items():
        print(f"- {name}: {path}")

    # brief insight generation
    m = report.metrics
    insights = []
    if m["total_tasks"] == 0:
        insights.append("No tasks available yet. Add tasks to generate productivity insights.")
    else:
        if m["completion_rate_pct"] >= 70:
            insights.append("Good progress: completion rate is strong (>= 70%).")
        else:
            insights.append("Completion rate is below 70%; focus on closing pending tasks.")
        if m["overdue_tasks"] > 0:
            insights.append(f"There are {m['overdue_tasks']} overdue task(s); prioritize them first.")
        else:
            insights.append("No overdue tasks. Deadlines are under control.")
        if m["on_time_completion_rate_pct"] >= 70:
            insights.append("Most completed tasks were finished on time.")
        elif m["completed_tasks"] > 0:
            insights.append("On-time completion is low; estimate deadlines more realistically.")
        if m["estimation_accuracy_pct"]:
            if m["estimation_accuracy_pct"] < 85:
                insights.append("Actual time exceeded estimates; consider adding buffer time.")
            elif m["estimation_accuracy_pct"] > 115:
                insights.append("Estimates are higher than actuals; you may be over-buffering.")
            else:
                insights.append("Time estimation is reasonably accurate.")
    print("\nInsights:")
    for item in insights:
        print(f"- {item}")


def handle_export(manager: TaskManager) -> None:
    default = str(manager.paths.csv_path)
    target = _prompt("Export CSV path", default=default)
    path = manager.export_csv(Path(target))
    print(f"Exported CSV to: {path}")


def handle_import(manager: TaskManager) -> None:
    source = _prompt("CSV file to import", default=str(manager.paths.csv_path))
    replace = _prompt("Replace existing tasks? (yes/no)", default="no").lower() in {"y", "yes"}
    imported = manager.import_csv(Path(source), replace=replace)
    print(f"Imported {len(imported)} task(s) from {source}.")


def handle_priority(manager: TaskManager) -> None:
    task_id = _prompt("Task ID").upper()
    print()
    print(manager.priority_report(task_id))


def run_menu(manager: TaskManager) -> int:
    _print_header()
    while True:
        _print_menu()
        choice = input("Select an option: ").strip()
        try:
            if choice == "1":
                handle_add(manager)
            elif choice == "2":
                handle_view(manager)
            elif choice == "3":
                handle_update(manager)
            elif choice == "4":
                handle_delete(manager)
            elif choice == "5":
                handle_complete(manager)
            elif choice == "6":
                handle_search(manager)
            elif choice == "7":
                handle_analysis(manager)
            elif choice == "8":
                handle_export(manager)
            elif choice == "9":
                handle_import(manager)
            elif choice == "10":
                handle_priority(manager)
            elif choice == "0":
                print("Goodbye.")
                return 0
            else:
                print("Invalid option. Please choose a valid menu number.")
        except TaskPulseError as exc:
            print(f"Error: {exc}")
        except KeyboardInterrupt:
            print("\nInterrupted. Returning to menu.")
        except EOFError:
            print("\nNo input available. Exiting.")
            return 0
        except ValueError as exc:
            print(f"Input error: {exc}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="taskpulse", description=APP_TAGLINE)
    parser.add_argument("--version", action="store_true", help="Show version and exit")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("menu", help="Run interactive menu (default)")
    sub.add_parser("list", help="List tasks")

    add = sub.add_parser("add", help="Add a task")
    add.add_argument("--title", required=True)
    add.add_argument("--description", default="")
    add.add_argument("--category", default="Other")
    add.add_argument("--priority", default="auto")
    add.add_argument("--status", default="Pending")
    add.add_argument("--due-date", required=True)
    add.add_argument("--estimated-minutes", default="30")
    add.add_argument("--actual-minutes", default=None)
    add.add_argument("--tags", default="")
    add.add_argument("--notes", default="")

    comp = sub.add_parser("complete", help="Mark a task complete")
    comp.add_argument("task_id")
    comp.add_argument("--actual-minutes", type=int, default=None)

    dele = sub.add_parser("delete", help="Delete a task")
    dele.add_argument("task_id")

    upd = sub.add_parser("update", help="Update a task field(s)")
    upd.add_argument("task_id")
    upd.add_argument("--title")
    upd.add_argument("--description")
    upd.add_argument("--category")
    upd.add_argument("--priority")
    upd.add_argument("--status")
    upd.add_argument("--due-date")
    upd.add_argument("--estimated-minutes")
    upd.add_argument("--actual-minutes")
    upd.add_argument("--tags")
    upd.add_argument("--notes")

    sea = sub.add_parser("search", help="Search/filter tasks")
    sea.add_argument("--keyword", default="")
    sea.add_argument("--category")
    sea.add_argument("--status")
    sea.add_argument("--priority")
    sea.add_argument("--overdue", action="store_true")
    sea.add_argument("--tag")

    sub.add_parser("analyze", help="Run analysis and generate charts")

    exp = sub.add_parser("export-csv", help="Export tasks to CSV")
    exp.add_argument("--path", default=None)

    imp = sub.add_parser("import-csv", help="Import tasks from CSV")
    imp.add_argument("--path", required=True)
    imp.add_argument("--replace", action="store_true")

    pri = sub.add_parser("priority", help="Explain priority for a task")
    pri.add_argument("task_id")

    demo = sub.add_parser("demo", help="Seed sample data, run analysis, print outputs")
    demo.add_argument("--force", action="store_true", help="Replace existing tasks with sample data")

    return parser


def run_cli(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        print(f"{APP_NAME} v{APP_VERSION}")
        return 0

    manager = TaskManager()
    command = args.command or "menu"
    try:
        if command == "menu":
            return run_menu(manager)
        if command == "list":
            print(manager.display_tasks())
            return 0
        if command == "add":
            task = manager.add_task(
                {
                    "title": args.title,
                    "description": args.description,
                    "category": args.category,
                    "priority": args.priority,
                    "status": args.status,
                    "due_date": args.due_date,
                    "estimated_minutes": args.estimated_minutes,
                    "actual_minutes": args.actual_minutes,
                    "tags": args.tags,
                    "notes": args.notes,
                }
            )
            print(f"Created: {task.short()}")
            return 0
        if command == "complete":
            task = manager.mark_complete(args.task_id, actual_minutes=args.actual_minutes)
            print(f"Completed: {task.short()}")
            return 0
        if command == "delete":
            task = manager.delete_task(args.task_id)
            print(f"Deleted: {task.id}")
            return 0
        if command == "update":
            changes = {
                "title": args.title,
                "description": args.description,
                "category": args.category,
                "priority": args.priority,
                "status": args.status,
                "due_date": args.due_date,
                "estimated_minutes": args.estimated_minutes,
                "actual_minutes": args.actual_minutes,
                "tags": args.tags,
                "notes": args.notes,
            }
            task = manager.update_task(args.task_id, {k: v for k, v in changes.items() if v is not None})
            print(f"Updated: {task.short()}")
            return 0
        if command == "search":
            results = manager.search_tasks(
                keyword=args.keyword,
                category=args.category,
                status=args.status,
                priority=args.priority,
                overdue_only=args.overdue,
                tag=args.tag,
            )
            print(manager.display_tasks(results))
            return 0
        if command == "analyze":
            handle_analysis(manager)
            return 0
        if command == "export-csv":
            path = manager.export_csv(Path(args.path) if args.path else None)
            print(f"Exported CSV to: {path}")
            return 0
        if command == "import-csv":
            imported = manager.import_csv(Path(args.path), replace=args.replace)
            print(f"Imported {len(imported)} task(s).")
            return 0
        if command == "priority":
            print(manager.priority_report(args.task_id))
            return 0
        if command == "demo":
            return run_demo(manager, force=args.force)
        parser.print_help()
        return 1
    except TaskPulseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


def run_demo(manager: TaskManager, *, force: bool = False) -> int:
    """Non-interactive demo used for screenshots/output traces."""
    existing = manager.list_tasks()
    if existing and not force:
        print(f"Using existing {len(existing)} task(s). (Use --force to replace with sample data.)")
    else:
        sample = _sample_tasks()
        manager.store.save(sample)
        manager.store.save_csv(sample)
        print(f"Seeded {len(sample)} sample tasks.")

    print()
    print(manager.display_tasks())
    print()
    handle_analysis(manager)
    return 0


def _sample_tasks():
    from datetime import datetime, timedelta
    from config.settings import today
    from .models import Task

    ref = today()
    now = datetime.now().replace(microsecond=0)
    rows = [
        dict(id="TSK-0001", title="Finish capstone report", description="Write final report and include charts", category="Study", priority="High", status="Completed", created_at=now - timedelta(days=10), due_date=ref - timedelta(days=2), completed_at=now - timedelta(days=3), estimated_minutes=180, actual_minutes=210, tags=["capstone","deadline"], notes="Submitted draft"),
        dict(id="TSK-0002", title="Prepare exam revision plan", description="Plan chapters for DBMS exam", category="Study", priority="Critical", status="In Progress", created_at=now - timedelta(days=5), due_date=ref + timedelta(days=2), completed_at=None, estimated_minutes=120, actual_minutes=45, tags=["exam","study"], notes="Focus on SQL"),
        dict(id="TSK-0003", title="Pay electricity bill", description="Pay monthly utility bill online", category="Finance", priority="High", status="Completed", created_at=now - timedelta(days=7), due_date=ref - timedelta(days=4), completed_at=now - timedelta(days=5), estimated_minutes=20, actual_minutes=15, tags=["bill","urgent"], notes=""),
        dict(id="TSK-0004", title="Gym workout", description="Strength training session", category="Health", priority="Medium", status="Pending", created_at=now - timedelta(days=1), due_date=ref + timedelta(days=1), completed_at=None, estimated_minutes=60, actual_minutes=None, tags=["fitness"], notes=""),
        dict(id="TSK-0005", title="Update resume", description="Add project and skills", category="Work", priority="Medium", status="Completed", created_at=now - timedelta(days=12), due_date=ref - timedelta(days=6), completed_at=now - timedelta(days=6), estimated_minutes=90, actual_minutes=80, tags=["career"], notes=""),
        dict(id="TSK-0006", title="Buy groceries", description="Weekly groceries and fruits", category="Errands", priority="Low", status="Pending", created_at=now - timedelta(days=2), due_date=ref - timedelta(days=1), completed_at=None, estimated_minutes=45, actual_minutes=None, tags=["home"], notes="Overdue example"),
        dict(id="TSK-0007", title="Client presentation", description="Prepare slides for client meeting", category="Work", priority="Critical", status="Completed", created_at=now - timedelta(days=9), due_date=ref - timedelta(days=1), completed_at=now - timedelta(days=2), estimated_minutes=150, actual_minutes=170, tags=["client","presentation"], notes=""),
        dict(id="TSK-0008", title="Read Python Pandas docs", description="Learn groupby and plotting", category="Study", priority="Low", status="Completed", created_at=now - timedelta(days=14), due_date=ref - timedelta(days=8), completed_at=now - timedelta(days=9), estimated_minutes=60, actual_minutes=50, tags=["python"], notes=""),
        dict(id="TSK-0009", title="Doctor appointment", description="Routine health checkup", category="Health", priority="High", status="Pending", created_at=now - timedelta(days=3), due_date=ref + timedelta(days=3), completed_at=None, estimated_minutes=90, actual_minutes=None, tags=["health"], notes=""),
        dict(id="TSK-0010", title="Backup laptop files", description="Backup documents to drive", category="Personal", priority="Medium", status="In Progress", created_at=now - timedelta(days=4), due_date=ref + timedelta(days=5), completed_at=None, estimated_minutes=40, actual_minutes=20, tags=["personal","backup"], notes=""),
        dict(id="TSK-0011", title="Team meeting follow-up", description="Send minutes and action items", category="Work", priority="High", status="Pending", created_at=now - timedelta(days=1), due_date=ref, completed_at=None, estimated_minutes=30, actual_minutes=None, tags=["work"], notes="Due today"),
        dict(id="TSK-0012", title="Practice coding problems", description="Solve 3 DSA problems", category="Study", priority="Medium", status="Pending", created_at=now - timedelta(days=2), due_date=ref + timedelta(days=4), completed_at=None, estimated_minutes=120, actual_minutes=None, tags=["coding"], notes=""),
    ]
    return [Task.create(row["id"], row, reference_date=ref) for row in rows]

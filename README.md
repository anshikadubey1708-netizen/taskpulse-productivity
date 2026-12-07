# TaskPulse – Integrated Task & Productivity Intelligence System

TaskPulse is a Python-based capstone project that helps users manage daily tasks, store records safely, analyze productivity trends, and generate visual insights. It runs as one application (CLI) with JSON/CSV storage, Pandas analysis, Matplotlib charts, validation, and tests.

## Features
- Task management: add, update, delete, search/filter, list, mark complete
- File storage: JSON (canonical) + CSV (export/mirror/import)
- Priority engine: explainable rule-based priority scoring (urgency, category, effort, keywords/tags)
- Analytics (Pandas): completion rate, on-time rate, overdue count, average completion time, estimated vs actual minutes, productivity score
- Visualizations (Matplotlib): saved charts for status, category, weekly trend, estimated vs actual, completion by priority
- Robustness: input validation, custom exceptions, safe file writes, corrupted-file backup handling
- Tests: pytest-based unit tests for validation, storage, service, and analytics

## Project Structure
```text
taskpulse-productivity/
  main.py
  requirements.txt
  README.md
  .gitignore
  config/settings.py
  src/taskpulse/
    __init__.py
    cli.py
    models.py
    validators.py
    priority.py
    storage.py
    service.py
    analytics.py
    visualization.py
    errors.py
  data/
    sample_tasks.json
    sample_tasks.csv
  docs/
    design.md
    test_report.md
    sample_output.md
    screenshots/
  outputs/
    figures/
    summaries/
  reports/
    final_report.md
  tests/
    test_validators.py
    test_storage.py
    test_service.py
    test_analytics.py
```

## Requirements
- Python 3.10+ (tested with Python 3.11)
- Packages: `pandas`, `matplotlib`, `pytest`

## Setup
```bash
cd taskpulse-productivity
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

## Run the Application
Interactive menu (main mode):
```bash
python main.py
```

CLI commands (non-interactive):
```bash
python main.py list
python main.py add --title "Finish assignment" --category Study --priority auto --status Pending --due-date 2026-05-20 --estimated-minutes 90 --tags "study,deadline"
python main.py search --category Study --status Pending
python main.py complete TSK-0001 --actual-minutes 75
python main.py update TSK-0002 --status "In Progress" --priority auto
python main.py delete TSK-0003
python main.py priority TSK-0002
python main.py analyze
python main.py export-csv --path data/tasks_export.csv
python main.py import-csv --path data/sample_tasks.csv --replace
```

## Demo (for screenshots/output traces)
This seeds sample data (or uses existing data), prints tasks, generates summaries and charts:
```bash
python main.py demo --force
```

Generated outputs:
- `outputs/summaries/` – metrics JSON, CSV summaries, `summary.txt`
- `outputs/figures/` – PNG charts
- `data/tasks.json` and `data/tasks.csv` – stored task records

## Run Tests
```bash
pytest -q
```

## Data Model
Each task record contains:
- `id` (TSK-0001 format)
- `title`, `description`
- `category` (Work/Study/Personal/Health/Finance/Errands/Other)
- `priority` (Low/Medium/High/Critical)
- `status` (Pending/In Progress/Completed)
- `created_at`, `due_date`, `completed_at`
- `estimated_minutes`, `actual_minutes`
- `tags`, `notes`

## Notes for Submission
- The app is one integrated project (not unrelated files).
- Sample records are included in `data/sample_tasks.csv` and `data/sample_tasks.json`.
- Charts and summaries are generated into `outputs/`.
- Design, test report, and final report are in `docs/` and `reports/`.

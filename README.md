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
  scripts/build_report_pdf.py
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
    submission_checklist.md
    screenshots/
      terminal_demo_output.txt
      error_handling_output.txt
  outputs/
    figures/            # 5 PNG charts
    summaries/          # metrics JSON, CSV summaries, summary.txt
  reports/
    final_report.md
    TaskPulse_Capstone_Submission.pdf
  tests/
    test_validators.py
    test_storage.py
    test_service.py
    test_analytics.py
```

## Requirements
- Python 3.10+ (developed and tested with Python 3.14.6)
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

## Sample Results
The bundled sample dataset (`data/sample_tasks.json`, 12 tasks) produces:

| Metric | Value |
|---|---|
| Total tasks | 12 |
| Completed / In Progress / Pending | 5 / 2 / 5 |
| Overdue | 1 |
| Completion rate | 41.67% |
| On-time completion | 100.0% |
| Average completion time | 5.4 days |
| Estimated vs actual minutes | 1005 vs 525 |
| Productivity score | 72.08 / 100 |

## Visual Insights
![Tasks by status](outputs/figures/tasks_by_status.png)

![Tasks by category](outputs/figures/tasks_by_category.png)

![Weekly completion trend](outputs/figures/weekly_completion_trend.png)

![Estimated vs actual minutes](outputs/figures/estimated_vs_actual.png)

![Completion by priority](outputs/figures/completion_by_priority.png)

## Output Traces & Evidence
- Terminal demo trace: [`docs/screenshots/terminal_demo_output.txt`](docs/screenshots/terminal_demo_output.txt)
- Error-handling trace: [`docs/screenshots/error_handling_output.txt`](docs/screenshots/error_handling_output.txt)
- Test report (22 automated cases): [`docs/test_report.md`](docs/test_report.md)
- Design document: [`docs/design.md`](docs/design.md)
- Final report (PDF): [`reports/TaskPulse_Capstone_Submission.pdf`](reports/TaskPulse_Capstone_Submission.pdf)

## Regenerate the Submission PDF
`scripts/build_report_pdf.py` rebuilds the submission PDF from the live project data.
The report body is plain black-and-white (black text, white tables, thin rules); only the
embedded Matplotlib charts contain colour.

```bash
python scripts/build_report_pdf.py
# writes reports/TaskPulse_Capstone_Submission.pdf
```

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

# TaskPulse Design Document

## 1. Problem
Students and professionals often track tasks in scattered notes, which makes it hard to know what is urgent, what is overdue, and how productively time is being used. TaskPulse solves this by providing one Python application for task management, persistent storage, productivity analysis, and visual reporting.

## 2. Goals
- Manage tasks in one place (CRUD + search/filter).
- Store records reliably in files (JSON/CSV).
- Analyze productivity trends using Pandas.
- Generate clear charts using Matplotlib.
- Handle invalid input and file errors gracefully.

## 3. Task Fields
| Field | Type | Description | Validation |
|---|---|---|---|
| id | string | Unique task ID (`TSK-0001`) | Required, pattern-based |
| title | string | Task name | Required, 3-120 chars |
| description | string | Task details | Optional, max 500 chars |
| category | enum | Work/Study/Personal/Health/Finance/Errands/Other | Must be allowed value |
| priority | enum | Low/Medium/High/Critical | Allowed value or auto-recommendation |
| status | enum | Pending/In Progress/Completed | Allowed value |
| created_at | datetime | Creation timestamp | ISO datetime |
| due_date | date | Deadline | ISO date / today / +N |
| completed_at | datetime/null | Completion timestamp | Required only when completed |
| estimated_minutes | int | Planned effort | 5-1440 |
| actual_minutes | int/null | Actual effort | 0-1440 |
| tags | list[str] | Labels for filtering | Normalized, max 8 |
| notes | string | Extra notes | Optional, max 1000 chars |

## 4. Category / Priority / Status Rules
### Categories
Work, Study, Personal, Health, Finance, Errands, Other.

### Status
- Pending: not started.
- In Progress: started but not done.
- Completed: finished; `completed_at` is set.

### Priority
User may set priority manually or use `auto`. Auto priority is calculated by a transparent score (0-100):
- Urgency (due date / overdue): up to 40
- Category impact: 4-14
- Effort size: 1-10
- In-progress bonus: +8
- Impact keyword bonus: +6
- Focus tag bonus: +5

Bands: Critical >= 60, High >= 42, Medium >= 24, Low < 24.

## 5. Storage Method
- **Primary:** `data/tasks.json` (canonical, structured, preserves types).
- **Secondary/export:** `data/tasks.csv` (easy to open in Excel/Sheets; required by capstone).
- Writes use atomic temp-file replacement to reduce corruption risk.
- Corrupt JSON is backed up before raising a clear error.

## 6. Modules
- `models.py` – Task dataclass and enums.
- `validators.py` – parsing/validation.
- `priority.py` – priority scoring and explanation.
- `storage.py` – JSON/CSV load/save/import/export.
- `service.py` – business logic / task manager.
- `analytics.py` – Pandas metrics and summaries.
- `visualization.py` – Matplotlib charts.
- `cli.py` – menu + command-line interface.
- `main.py` – entry point.

## 7. Expected Outputs
- Console task table and operation confirmations.
- `outputs/summaries/productivity_metrics.json`
- `outputs/summaries/by_category.csv`, `by_priority.csv`, `by_status.csv`, `weekly_trend.csv`, `estimated_vs_actual.csv`
- `outputs/summaries/summary.txt`
- Charts in `outputs/figures/*.png`

## 8. Error Handling & Testing
- Custom exceptions: `ValidationError`, `NotFoundError`, `StorageError`.
- Handles invalid input, missing IDs, bad dates, invalid CSV/JSON, and file I/O issues.
- Pytest tests cover valid, invalid, and boundary cases.

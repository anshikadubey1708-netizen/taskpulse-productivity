# Final Report – TaskPulse (Capstone Project)

## 1. Project Title
**TaskPulse: Integrated Task & Productivity Intelligence System**

## 2. Objective
To design and implement one integrated Python application that helps users manage tasks, store records in files, analyze productivity trends, and generate visual insights for better planning and time management.

## 3. Problem Statement
Students and professionals often track tasks informally, which leads to missed deadlines, poor prioritization, and little visibility into productivity patterns. TaskPulse provides a single system to record tasks, monitor progress, and analyze performance using stored data.

## 4. System Design (Phase 1)
### 4.1 Task Fields
Each task stores: `id`, `title`, `description`, `category`, `priority`, `status`, `created_at`, `due_date`, `completed_at`, `estimated_minutes`, `actual_minutes`, `tags`, `notes`.

### 4.2 Categories
Work, Study, Personal, Health, Finance, Errands, Other.

### 4.3 Priority Rules
Priority can be set manually or auto-recommended using an explainable score (0-100):
- Urgency (days until due / overdue)
- Category impact
- Effort size
- In-progress bonus
- Impact keywords (exam/deadline/client/etc.)
- Focus tags

Priority bands: Critical (>=60), High (>=42), Medium (>=24), Low (<24).

### 4.4 Storage Method
- JSON (`data/tasks.json`) is the canonical store.
- CSV (`data/tasks.csv`) is mirrored/exported for spreadsheet use and capstone requirement.
- Writes use atomic temp-file replacement; corrupted JSON is backed up with a clear error.

### 4.5 Modules
- `config/settings.py` – paths and constants
- `src/taskpulse/models.py` – data model
- `src/taskpulse/validators.py` – validation/parsing
- `src/taskpulse/priority.py` – priority scoring
- `src/taskpulse/storage.py` – JSON/CSV persistence
- `src/taskpulse/service.py` – task operations (CRUD/search)
- `src/taskpulse/analytics.py` – Pandas metrics
- `src/taskpulse/visualization.py` – Matplotlib charts
- `src/taskpulse/cli.py` – menu/CLI app
- `main.py` – entry point

## 5. Implementation (Phase 2)
Implemented features:
- Add task
- Update task
- Delete task
- Mark task complete
- Search/filter tasks (keyword/category/status/priority/tag/overdue/date range)
- Display tasks in tabular form
- Save/load JSON records
- Export/import CSV
- Input validation and clear error messages

The project runs as one application:
```bash
python main.py
```

## 6. Productivity Analysis & Visualization (Phase 3)
Pandas is used to compute:
- Total/completed/pending/in-progress/overdue tasks
- Completion rate (%)
- On-time completion rate (%)
- Average completion time (days)
- Estimated vs actual minutes
- Estimation accuracy (%)
- Productivity score (weighted composite)

Generated charts (Matplotlib, saved as PNG):
1. `outputs/figures/tasks_by_status.png`
2. `outputs/figures/tasks_by_category.png`
3. `outputs/figures/weekly_completion_trend.png`
4. `outputs/figures/estimated_vs_actual.png`
5. `outputs/figures/completion_by_priority.png`

Generated summaries:
- `outputs/summaries/productivity_metrics.json`
- `outputs/summaries/by_category.csv`
- `outputs/summaries/by_priority.csv`
- `outputs/summaries/by_status.csv`
- `outputs/summaries/weekly_trend.csv`
- `outputs/summaries/estimated_vs_actual.csv`
- `outputs/summaries/summary.txt`

## 7. Testing & Exception Handling (Phase 4)
### Validation / Exception Handling
- `ValidationError` for bad input (short title, invalid date, invalid enum, bad estimate/tags etc.)
- `NotFoundError` for missing task IDs
- `StorageError` for file read/write/parse issues (including corrupted JSON backup)
- CLI catches expected errors and shows user-friendly messages (no crash).

### Automated Tests
Pytest test suite covers validators, storage, service CRUD/search, and analytics.
Result:
```text
22 passed
```

### Manual Evidence
- `docs/sample_output.md` contains demo output trace.
- `docs/screenshots/terminal_demo_output.txt` contains terminal run trace.
- Charts in `outputs/figures/` serve as visual evidence.

## 8. Results (Sample Run)
Using the included sample dataset (12 tasks), the demo produced:
- Completed: 5
- In Progress: 2
- Pending: 5
- Overdue: 1
- Completion rate: 41.67%
- On-time completion: 100.0%
- Avg completion days: 5.4
- Productivity score: 72.08/100

Insights generated:
- Completion rate is below 70%; focus on closing pending tasks.
- 1 overdue task should be prioritized.
- Completed tasks were finished on time.
- Estimates were higher than actuals (over-buffering).

## 9. How to Run
```bash
pip install -r requirements.txt
python main.py
# or
python main.py demo --force
pytest -q
```

## 10. Conclusion
TaskPulse meets the capstone requirements by integrating task management, file storage, data analysis, visualization, testing, and exception handling into one Python application. It provides both operational task tracking and actionable productivity insights.

## 11. Limitations / Future Scope
- Add a GUI/web interface (Streamlit/Tkinter).
- Add user authentication and multi-user support.
- Add reminders/notifications.
- Add SQLite database option for larger datasets.
- Add richer trend analytics (monthly, streaks, burndown).

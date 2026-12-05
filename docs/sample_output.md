# Sample Output Trace

## Command
```bash
python main.py demo --force
```

## Output (captured)
```text
Seeded 12 sample tasks.

ID        Status       Priority  Due          Category   Title
------------------------------------------------------------------------------------------------
TSK-0001  Completed    High      2026-12-03   Study      Finish capstone report
TSK-0002  In Progress  Critical  2026-12-07   Study      Prepare exam revision plan
TSK-0003  Completed    High      2026-12-01   Finance    Pay electricity bill
TSK-0004  Pending      Medium    2026-12-06   Health     Gym workout
TSK-0005  Completed    Medium    2026-11-29   Work       Update resume
TSK-0006  Pending      Low       2026-12-04   Errands   !Buy groceries
TSK-0007  Completed    Critical  2026-12-04   Work       Client presentation
TSK-0008  Completed    Low       2026-11-27   Study      Read Python Pandas docs
TSK-0009  Pending      High      2026-12-08   Health     Doctor appointment
TSK-0010  In Progress  Medium    2026-12-10   Personal   Backup laptop files
TSK-0011  Pending      High      2026-12-05   Work       Team meeting follow-up
TSK-0012  Pending      Medium    2026-12-09   Study      Practice coding problems
------------------------------------------------------------------------------------------------
Total: 12 task(s)

Productivity Metrics
----------------------------------------
Total tasks:             12
Completed:               5
In progress:             2
Pending:                 5
Overdue:                 1
Completion rate:         41.67%
On-time completion:      100.0%
Avg completion days:     5.4
Total estimated minutes: 1005
Total actual minutes:    525
Estimation accuracy:     191.43%
Productivity score:      72.08/100

Saved summaries:
- outputs/summaries/productivity_metrics.json
- outputs/summaries/by_category.csv
- outputs/summaries/by_priority.csv
- outputs/summaries/by_status.csv
- outputs/summaries/weekly_trend.csv
- outputs/summaries/estimated_vs_actual.csv
- outputs/summaries/summary.txt

Saved charts:
- outputs/figures/tasks_by_status.png
- outputs/figures/tasks_by_category.png
- outputs/figures/weekly_completion_trend.png
- outputs/figures/estimated_vs_actual.png
- outputs/figures/completion_by_priority.png

Insights:
- Completion rate is below 70%; focus on closing pending tasks.
- There are 1 overdue task(s); prioritize them first.
- Most completed tasks were finished on time.
- Estimates are higher than actuals; you may be over-buffering.
```

## Error-handling example
```text
Select an option: 1
Title: Hi
Error: Title must contain at least 3 character(s).

Select an option: 4
Task ID to delete: TSK-9999
Error: Task 'TSK-9999' was not found.
```

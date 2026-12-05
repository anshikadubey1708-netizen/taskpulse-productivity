# Test Report – TaskPulse

## Scope
Automated tests (pytest) and manual CLI checks covering task management, storage, analytics, and error handling.

## Environment
- OS: Windows
- Python: 3.14.6
- Libraries: pandas, matplotlib, pytest

## Automated Test Cases

| ID | Area | Test Case | Input / Scenario | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|---|
| T01 | Validation | Valid title accepted | `"  Finish report  "` | Trimmed title returned | Passed | PASS |
| T02 | Validation | Short title rejected | `"Hi"` | `ValidationError` | Passed | PASS |
| T03 | Validation | Date parsing (ISO/relative) | `2026-05-11`, `today`, `+2` | Correct `date` objects | Passed | PASS |
| T04 | Validation | Invalid date rejected | `"not-a-date"` | `ValidationError` | Passed | PASS |
| T05 | Validation | Estimate bounds | `30`, `None`, `0`, `2000` | Default/accept/reject | Passed | PASS |
| T06 | Validation | Tag normalization | `"Exam, study, exam"` | `['exam','study']` (deduped) | Passed | PASS |
| T07 | Validation | Completed payload rule | completed task with completed_at | accepted | Passed | PASS |
| T08 | Validation | Invalid completion state | Pending + completed_at | `ValidationError` | Passed | PASS |
| T09 | Storage | Save/load round trip | save 2 tasks | loaded sorted by id | Passed | PASS |
| T10 | Storage | Missing file behavior | no tasks.json | returns empty list, creates file | Passed | PASS |
| T11 | Storage | Corrupt JSON handling | broken JSON file | `StorageError` + backup created | Passed | PASS |
| T12 | Storage | CSV export/import | export then import | tasks imported | Passed | PASS |
| T13 | Storage | Import conflict | import existing IDs w/o replace | `StorageError` | Passed | PASS |
| T14 | Service | CRUD flow | add/get/update/delete | all operations succeed | Passed | PASS |
| T15 | Service | Mark complete | complete existing task | status completed, actual set | Passed | PASS |
| T16 | Service | Search/filter | keyword/category/tag/status filters | correct matches | Passed | PASS |
| T17 | Service | Delete missing | delete `TSK-9999` | `NotFoundError` | Passed | PASS |
| T18 | Service | Invalid add | title too short | `ValidationError` | Passed | PASS |
| T19 | Service | Auto priority | urgent deadline/title | priority assigned | Passed | PASS |
| T20 | Service | CSV import/export | export/import via manager | file created + imported | Passed | PASS |
| T21 | Analytics | Metrics calculation | 3 tasks mixed statuses | correct totals/rates/overdue | Passed | PASS |
| T22 | Analytics | Empty dataset | no tasks | zero metrics, empty frames | Passed | PASS |

## Automated Result
Command:
```bash
python -m pytest -q
```
Result:
```text
22 passed in 1.10s
```

## Manual / CLI Checks
| ID | Scenario | Command/Input | Expected | Actual | Status |
|---|---|---|---|---|---|
| M01 | Demo run / end-to-end | `python main.py demo --force` | seeds tasks, prints table, creates summaries/charts | summaries + 5 charts created | PASS |
| M02 | List tasks | `python main.py list` | tabular task list | displayed 12 tasks | PASS |
| M03 | Invalid input (manual) | add title `"Hi"` | validation message, no crash | `Error: Title must contain at least 3 character(s).` | PASS |
| M04 | Missing ID (manual) | delete `TSK-9999` | not found message | `Error: Task 'TSK-9999' was not found.` | PASS |
| M05 | Corrupt file handling | broken `tasks.json` | clear storage error + backup | handled by storage exception path | PASS |

## Conclusion
The system meets the functional requirements for task CRUD, file storage, analysis/visualization, validation, and exception handling. All automated tests passed.

from __future__ import annotations

from datetime import date

import pytest

from taskpulse.errors import ValidationError
from taskpulse.validators import clean_title, parse_date, parse_estimate, parse_tags, validate_task_payload


def test_clean_title_valid():
    assert clean_title("  Finish report  ") == "Finish report"


def test_clean_title_rejects_short():
    with pytest.raises(ValidationError):
        clean_title("Hi")


def test_parse_date_relative_and_iso():
    ref = date(2026, 5, 10)
    assert parse_date("2026-05-11", reference=ref) == date(2026, 5, 11)
    assert parse_date("today", reference=ref) == ref
    assert parse_date("tomorrow", reference=ref) == date(2026, 5, 11)
    assert parse_date("+2", reference=ref) == date(2026, 5, 12)


def test_parse_date_rejects_invalid():
    with pytest.raises(ValidationError):
        parse_date("not-a-date", reference=date(2026, 5, 10))


def test_parse_estimate_bounds():
    assert parse_estimate("30") == 30
    assert parse_estimate(None) == 30
    with pytest.raises(ValidationError):
        parse_estimate(0)
    with pytest.raises(ValidationError):
        parse_estimate(2000)


def test_parse_tags_normalizes():
    assert parse_tags("Exam, study, exam; Python ") == ["exam", "study", "python"]
    with pytest.raises(ValidationError):
        parse_tags("a")


def test_validate_task_payload_complete_status_sets_rules():
    ref = date(2026, 5, 10)
    payload = validate_task_payload(
        {
            "title": "Test task",
            "description": "",
            "category": "Study",
            "priority": "High",
            "status": "Completed",
            "created_at": "2026-05-01 09:00:00",
            "due_date": "2026-05-09",
            "completed_at": "2026-05-09 10:00:00",
            "estimated_minutes": 60,
            "actual_minutes": 50,
            "tags": "study",
            "notes": "",
        },
        reference_date=ref,
    )
    assert payload["status"].name == "COMPLETED"
    assert payload["completed_at"] is not None


def test_validate_task_payload_rejects_completed_at_for_pending():
    ref = date(2026, 5, 10)
    with pytest.raises(ValidationError):
        validate_task_payload(
            {
                "title": "Test task",
                "category": "Work",
                "priority": "Low",
                "status": "Pending",
                "created_at": "2026-05-01 09:00:00",
                "due_date": "2026-05-12",
                "completed_at": "2026-05-02 10:00:00",
                "estimated_minutes": 30,
            },
            reference_date=ref,
        )

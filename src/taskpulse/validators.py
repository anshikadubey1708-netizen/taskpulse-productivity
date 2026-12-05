"""Validation and normalisation helpers.

Every value that enters TaskPulse - from the interactive menu, argparse or a
CSV/JSON file - passes through these functions.  The helpers raise
``ValidationError`` with human-readable messages so the CLI can report problems
instead of crashing with a traceback.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any, Iterable, TypeVar

from config.settings import (
    CATEGORIES,
    DEFAULT_ESTIMATE_MINUTES,
    MAX_ACTUAL_MINUTES,
    MAX_DESCRIPTION_LENGTH,
    MAX_ESTIMATE_MINUTES,
    MAX_NOTES_LENGTH,
    MAX_TAG_LENGTH,
    MAX_TAGS,
    MAX_TITLE_LENGTH,
    MIN_ESTIMATE_MINUTES,
    PRIORITIES,
    STATUSES,
)
from .errors import ValidationError

E = TypeVar("E", bound=Enum)

ID_PATTERN = re.compile(r"^TSK-\d{4,}$")
TAG_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
CONTROL_PATTERN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def clean_text(
    value: Any,
    field: str,
    *,
    min_length: int = 1,
    max_length: int = 200,
    required: bool = True,
    multiline: bool = False,
) -> str:
    """Trim, type-check and length-check a text field."""

    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text, got {type(value).__name__}.")

    text = value.strip()
    if not text:
        if required:
            raise ValidationError(f"{field} is required and cannot be blank.")
        return ""

    if not multiline and ("\n" in text or "\r" in text):
        raise ValidationError(f"{field} must be a single line.")
    if CONTROL_PATTERN.search(text):
        raise ValidationError(f"{field} contains unsupported control characters.")
    if len(text) < min_length:
        raise ValidationError(
            f"{field} must contain at least {min_length} character(s)."
        )
    if len(text) > max_length:
        raise ValidationError(
            f"{field} is too long ({len(text)} characters); the maximum is {max_length}."
        )
    return text


def clean_title(value: Any) -> str:
    return clean_text(value, "Title", min_length=3, max_length=MAX_TITLE_LENGTH)


def clean_description(value: Any) -> str:
    return clean_text(
        value,
        "Description",
        max_length=MAX_DESCRIPTION_LENGTH,
        required=False,
        multiline=True,
    )


def clean_notes(value: Any) -> str:
    return clean_text(
        value,
        "Notes",
        max_length=MAX_NOTES_LENGTH,
        required=False,
        multiline=True,
    )


def parse_enum(value: Any, enum_class: type[E], field: str) -> E:
    """Case-insensitive enum parsing with a helpful list of allowed values."""

    if isinstance(value, enum_class):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required.")
    lookup = {member.value.lower(): member for member in enum_class}
    key = value.strip().lower()
    if key in lookup:
        return lookup[key]
    allowed = ", ".join(member.value for member in enum_class)
    raise ValidationError(f"Invalid {field.lower()} '{value}'. Choose one of: {allowed}.")


def parse_int(
    value: Any,
    field: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
    required: bool = True,
    default: int | None = None,
) -> int | None:
    """Parse an integer (rejecting booleans and decimals) inside a range."""

    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            if default is not None:
                return default
            raise ValidationError(f"{field} is required.")
        return None
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be a whole number.")
    if isinstance(value, int):
        number = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise ValidationError(f"{field} must be a whole number.")
        number = int(value)
    elif isinstance(value, str):
        text = value.strip().replace(",", "")
        if not re.fullmatch(r"[+-]?\d+", text):
            raise ValidationError(f"{field} must be a whole number, got '{value}'.")
        number = int(text)
    else:
        raise ValidationError(f"{field} must be a whole number.")

    if minimum is not None and number < minimum:
        raise ValidationError(f"{field} cannot be less than {minimum}.")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{field} cannot be greater than {maximum}.")
    return number


def parse_estimate(value: Any) -> int:
    result = parse_int(
        value,
        "Estimated minutes",
        minimum=MIN_ESTIMATE_MINUTES,
        maximum=MAX_ESTIMATE_MINUTES,
        required=False,
        default=DEFAULT_ESTIMATE_MINUTES,
    )
    return int(result if result is not None else DEFAULT_ESTIMATE_MINUTES)


def parse_actual(value: Any) -> int | None:
    return parse_int(
        value,
        "Actual minutes",
        minimum=0,
        maximum=MAX_ACTUAL_MINUTES,
        required=False,
    )


def parse_date(
    value: Any,
    field: str = "Due date",
    *,
    reference: date | None = None,
    allow_past: bool = True,
) -> date:
    """Parse flexible date input.

    Accepted formats: ``YYYY-MM-DD``, ``DD-MM-YYYY``, ``DD/MM/YYYY``,
    ``today``, ``tomorrow``, ``yesterday``, ``+3`` and ``in 3 days``.
    """

    ref = reference or datetime.now().date()
    original = value

    if isinstance(value, datetime):
        parsed = value.date()
    elif isinstance(value, date):
        parsed = value
    elif isinstance(value, str):
        text = value.strip().lower()
        if not text:
            raise ValidationError(f"{field} is required.")
        if text == "today":
            parsed = ref
        elif text == "tomorrow":
            parsed = ref + timedelta(days=1)
        elif text == "yesterday":
            parsed = ref - timedelta(days=1)
        elif re.fullmatch(r"\+\s*\d+", text):
            parsed = ref + timedelta(days=int(re.sub(r"\D", "", text)))
        elif match := re.fullmatch(r"in\s+(\d+)\s+days?", text):
            parsed = ref + timedelta(days=int(match.group(1)))
        else:
            parsed = None
            for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
                try:
                    parsed = datetime.strptime(text, pattern).date()
                    break
                except ValueError:
                    continue
            if parsed is None:
                raise ValidationError(
                    f"Invalid {field.lower()} '{original}'. Use YYYY-MM-DD, "
                    "DD-MM-YYYY, today, tomorrow or +N."
                )
    else:
        raise ValidationError(f"{field} must be a date.")

    earliest = ref - timedelta(days=365 * 5)
    latest = ref + timedelta(days=365 * 10)
    if parsed < earliest:
        raise ValidationError(f"{field} cannot be more than 5 years in the past.")
    if parsed > latest:
        raise ValidationError(f"{field} cannot be more than 10 years in the future.")
    if not allow_past and parsed < ref:
        raise ValidationError(f"{field} cannot be in the past.")
    return parsed


def parse_datetime(
    value: Any,
    field: str,
    *,
    required: bool = True,
) -> datetime | None:
    """Parse an ISO-ish timestamp; date-only values become midnight."""

    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise ValidationError(f"{field} is required.")
        return None
    if isinstance(value, datetime):
        return value.replace(microsecond=0)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, str):
        text = value.strip()
        try:
            return datetime.fromisoformat(text).replace(microsecond=0)
        except ValueError:
            pass
        for pattern in ("%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(text, pattern).replace(microsecond=0)
            except ValueError:
                continue
    raise ValidationError(
        f"Invalid {field.lower()} '{value}'. Use ISO format, e.g. 2026-02-14 09:30."
    )


def parse_tags(value: Any) -> list[str]:
    """Normalise tags from a list or a comma/semicolon separated string."""

    if value is None:
        return []
    if isinstance(value, str):
        raw: Iterable[Any] = re.split(r"[,;]", value)
    elif isinstance(value, (list, tuple, set)):
        raw = value
    else:
        raise ValidationError("Tags must be a comma-separated string or a list.")

    tags: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise ValidationError("Each tag must be text.")
        tag = item.strip().lower().replace(" ", "-")
        if not tag:
            continue
        if len(tag) < 2 or len(tag) > MAX_TAG_LENGTH:
            raise ValidationError(
                f"Tag '{tag}' must be between 2 and {MAX_TAG_LENGTH} characters."
            )
        if not TAG_PATTERN.fullmatch(tag):
            raise ValidationError(
                f"Tag '{tag}' may only contain letters, numbers, hyphens and underscores."
            )
        if tag not in seen:
            seen.add(tag)
            tags.append(tag)
    if len(tags) > MAX_TAGS:
        raise ValidationError(f"A task can have at most {MAX_TAGS} tags.")
    return tags


def parse_task_id(value: Any) -> str:
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value.strip().upper()):
        raise ValidationError("Task id must look like TSK-0001.")
    return value.strip().upper()


def validate_task_payload(payload: dict[str, Any], *, reference_date: date) -> dict[str, Any]:
    """Validate and normalise a complete task payload used by models/service."""

    title = clean_title(payload.get("title"))
    description = clean_description(payload.get("description"))
    category = parse_enum(payload.get("category", "Other"), _category_enum(), "Category")
    priority = parse_enum(payload.get("priority", "Medium"), _priority_enum(), "Priority")
    status = parse_enum(payload.get("status", "Pending"), _status_enum(), "Status")
    due_date = parse_date(payload.get("due_date"), reference=reference_date)
    estimated = parse_estimate(payload.get("estimated_minutes"))
    actual = parse_actual(payload.get("actual_minutes"))
    tags = parse_tags(payload.get("tags"))
    notes = clean_notes(payload.get("notes"))

    created_at = parse_datetime(
        payload.get("created_at") or datetime.now().replace(microsecond=0),
        "Created at",
    )
    completed_at = parse_datetime(
        payload.get("completed_at"), "Completed at", required=False
    )

    if status == _status_enum().COMPLETED:
        if completed_at is None:
            completed_at = datetime.now().replace(microsecond=0)
    else:
        if completed_at is not None:
            raise ValidationError("Completed at can only be set when status is Completed.")
        actual = actual if actual is not None else None

    if completed_at is not None and completed_at < created_at:
        raise ValidationError("Completed at cannot be earlier than created at.")
    if completed_at is not None and completed_at.date() > reference_date:
        raise ValidationError("Completed at cannot be in the future.")
    if actual is not None and status != _status_enum().COMPLETED and actual > estimated * 3:
        # Time can be logged on an in-progress task, but wildly large values are
        # usually a typo.  Completed tasks are allowed to exceed estimates.
        raise ValidationError(
            "Actual minutes look too large for an unfinished task; please check the value."
        )

    return {
        "title": title,
        "description": description,
        "category": category,
        "priority": priority,
        "status": status,
        "created_at": created_at,
        "due_date": due_date,
        "completed_at": completed_at,
        "estimated_minutes": estimated,
        "actual_minutes": actual,
        "tags": tags,
        "notes": notes,
    }


def _category_enum():
    from .models import Category

    return Category


def _priority_enum():
    from .models import Priority

    return Priority


def _status_enum():
    from .models import Status

    return Status


def parse_category(value: Any):
    return parse_enum(value, _category_enum(), "Category")


def parse_priority(value: Any):
    return parse_enum(value, _priority_enum(), "Priority")


def parse_status(value: Any):
    return parse_enum(value, _status_enum(), "Status")


def assert_known_categories(values: Iterable[str]) -> None:
    """Used by tests/tools that need to verify configuration drift."""

    for value in values:
        if value not in CATEGORIES:
            raise ValidationError(f"Unknown category in configuration: {value}")
    for value in PRIORITIES:
        if value not in PRIORITIES:
            raise ValidationError("Priority configuration is inconsistent.")
    for value in STATUSES:
        if value not in STATUSES:
            raise ValidationError("Status configuration is inconsistent.")

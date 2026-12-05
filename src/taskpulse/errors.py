"""Custom exception hierarchy used across TaskPulse."""

from __future__ import annotations


class TaskPulseError(Exception):
    """Base class for every expected application error."""


class ValidationError(TaskPulseError):
    """Raised when user input or stored data fails validation."""


class NotFoundError(TaskPulseError):
    """Raised when a task id does not exist."""


class DuplicateError(TaskPulseError):
    """Raised when a record would violate a uniqueness rule."""


class StorageError(TaskPulseError):
    """Raised when reading or writing a data file fails."""


class ImportError(TaskPulseError):
    """Raised when an imported file cannot be processed safely."""

"""Central configuration for TaskPulse.

All runtime paths are derived from the project root so the application can be
started from any working directory.  Tests build their own :class:`AppPaths`
pointing at a temporary folder.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

APP_NAME = "TaskPulse"
APP_TAGLINE = "Integrated Task & Productivity Intelligence System"
APP_VERSION = "1.0.0"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CATEGORIES: tuple[str, ...] = (
    "Work",
    "Study",
    "Personal",
    "Health",
    "Finance",
    "Errands",
    "Other",
)

PRIORITIES: tuple[str, ...] = ("Low", "Medium", "High", "Critical")

STATUSES: tuple[str, ...] = ("Pending", "In Progress", "Completed")

DEFAULT_ESTIMATE_MINUTES = 30
MIN_ESTIMATE_MINUTES = 5
MAX_ESTIMATE_MINUTES = 1440
MAX_ACTUAL_MINUTES = 1440
MAX_TITLE_LENGTH = 120
MAX_DESCRIPTION_LENGTH = 500
MAX_NOTES_LENGTH = 1000
MAX_TAGS = 8
MAX_TAG_LENGTH = 20


@dataclass(frozen=True)
class AppPaths:
    """Every folder and file the application writes to."""

    root: Path

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def json_path(self) -> Path:
        return self.data_dir / "tasks.json"

    @property
    def csv_path(self) -> Path:
        return self.data_dir / "tasks.csv"

    @property
    def backup_path(self) -> Path:
        return self.data_dir / "tasks.backup.json"

    @property
    def figures_dir(self) -> Path:
        return self.root / "outputs" / "figures"

    @property
    def summaries_dir(self) -> Path:
        return self.root / "outputs" / "summaries"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    @property
    def docs_dir(self) -> Path:
        return self.root / "docs"

    @property
    def screenshots_dir(self) -> Path:
        return self.docs_dir / "screenshots"

    @property
    def logs_dir(self) -> Path:
        return self.root / "logs"

    def ensure(self) -> "AppPaths":
        for folder in (
            self.data_dir,
            self.figures_dir,
            self.summaries_dir,
            self.reports_dir,
            self.docs_dir,
            self.screenshots_dir,
            self.logs_dir,
        ):
            folder.mkdir(parents=True, exist_ok=True)
        return self

    @classmethod
    def default(cls) -> "AppPaths":
        return cls(root=PROJECT_ROOT).ensure()


def today() -> date:
    """Single place to obtain the current date (monkeypatched in tests)."""

    return datetime.now().date()

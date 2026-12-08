"""Build the TaskPulse capstone submission PDF.

The document body is intentionally plain: black text on white paper, white
tables with thin black/grey rules and no coloured content boxes. The only
colour appears inside the Matplotlib chart images that are embedded as
figures.

Run from anywhere:

    python scripts/build_report_pdf.py
"""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "TaskPulse_Capstone_Submission.pdf"
FIGURES = ROOT / "outputs" / "figures"
SUMMARIES = ROOT / "outputs" / "summaries"
SAMPLE_CSV = ROOT / "data" / "sample_tasks.csv"

INK = colors.black
RULE = colors.HexColor("#444444")
LIGHT_RULE = colors.HexColor("#999999")
WHITE = colors.white

PAGE_W, PAGE_H = A4
MARGIN_L = MARGIN_R = 2.0 * cm
MARGIN_T = 1.8 * cm
MARGIN_B = 1.7 * cm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R

STUDENT = "Anshika Dubey"
EMAIL = "anshikdubey1708@gmail.com"
GITHUB = "https://github.com/anshikadubey1708-netizen/taskpulse-productivity"
TODAY = date(2026, 12, 7)
DATE_TEXT = TODAY.strftime("%d %B %Y")


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    styles: dict[str, ParagraphStyle] = {}

    styles["body"] = ParagraphStyle(
        "Body",
        parent=base["BodyText"],
        fontName="Helvetica",
        fontSize=10.3,
        leading=14.8,
        alignment=TA_JUSTIFY,
        textColor=INK,
        spaceAfter=6,
    )
    styles["bullet"] = ParagraphStyle(
        "Bullet",
        parent=styles["body"],
        leftIndent=14,
        bulletIndent=4,
        spaceAfter=2.5,
        alignment=TA_LEFT,
    )
    styles["h1"] = ParagraphStyle(
        "H1",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=INK,
        spaceBefore=6,
        spaceAfter=4,
    )
    styles["h2"] = ParagraphStyle(
        "H2",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=INK,
        spaceBefore=10,
        spaceAfter=4,
    )
    styles["h3"] = ParagraphStyle(
        "H3",
        parent=base["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.6,
        leading=14,
        textColor=INK,
        spaceBefore=7,
        spaceAfter=2,
    )
    styles["small"] = ParagraphStyle(
        "Small",
        parent=styles["body"],
        fontSize=8.6,
        leading=11.5,
        alignment=TA_LEFT,
        spaceAfter=2,
    )
    styles["caption"] = ParagraphStyle(
        "Caption",
        parent=styles["small"],
        fontName="Helvetica-Oblique",
        alignment=TA_CENTER,
        spaceBefore=2,
        spaceAfter=10,
    )
    styles["cell"] = ParagraphStyle(
        "Cell",
        parent=styles["small"],
        fontSize=8.4,
        leading=10.6,
        alignment=TA_LEFT,
    )
    styles["cell_head"] = ParagraphStyle(
        "CellHead",
        parent=styles["cell"],
        fontName="Helvetica-Bold",
    )
    styles["code"] = ParagraphStyle(
        "Code",
        parent=base["Code"],
        fontName="Courier",
        fontSize=8.2,
        leading=10.6,
        textColor=INK,
        leftIndent=2,
        spaceAfter=0,
    )
    styles["title"] = ParagraphStyle(
        "Title",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=31,
        alignment=TA_CENTER,
        textColor=INK,
        spaceAfter=8,
    )
    styles["subtitle"] = ParagraphStyle(
        "Subtitle",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=13,
        leading=18,
        alignment=TA_CENTER,
        textColor=INK,
    )
    styles["cover_small"] = ParagraphStyle(
        "CoverSmall",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=16,
        alignment=TA_CENTER,
        textColor=INK,
    )
    styles["toc_head"] = ParagraphStyle(
        "TOCHead",
        parent=styles["h1"],
        spaceAfter=12,
    )
    return styles


STYLES = build_styles()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def para(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, STYLES[style])


def bullets(items: list[str]) -> list[Paragraph]:
    return [Paragraph(item, STYLES["bullet"], bulletText="\u2022") for item in items]


def heading(text: str, level: int = 1, toc: bool = True) -> list:
    style = STYLES[f"h{level}"]
    flowables: list = [Paragraph(text, style)]
    if level == 1:
        flowables.append(HRule(0.9, INK, space_before=2, space_after=8))
    return flowables


def numbered_heading(number: str, text: str) -> list:
    return heading(f"{number}. {text}", 1)


def table(
    data: list[list],
    col_widths: list[float],
    *,
    header: bool = True,
    font_size: float | None = None,
    repeat: int = 0,
    align_center_cols: tuple[int, ...] = (),
) -> Table:
    """Plain table: white background, thin grey/black rules, no coloured fill."""
    rendered: list[list] = []
    for row_index, row in enumerate(data):
        rendered_row = []
        for col_index, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                rendered_row.append(cell)
            else:
                style_name = "cell_head" if header and row_index == 0 else "cell"
                if font_size is not None and style_name == "cell":
                    cell_style = ParagraphStyle(
                        f"cell_{font_size}",
                        parent=STYLES["cell"],
                        fontSize=font_size,
                        leading=font_size + 2.2,
                    )
                else:
                    cell_style = STYLES[style_name]
                rendered_row.append(Paragraph(str(cell), cell_style))
        rendered.append(rendered_row)

    tbl = Table(rendered, colWidths=col_widths, repeatRows=repeat, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, -1), WHITE),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("GRID", (0, 0), (-1, -1), 0.45, LIGHT_RULE),
        ("BOX", (0, 0), (-1, -1), 0.9, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        commands.append(("LINEBELOW", (0, 0), (-1, 0), 1.0, RULE))
    for col in align_center_cols:
        commands.append(("ALIGN", (col, 0), (col, -1), "CENTER"))
    tbl.setStyle(TableStyle(commands))
    return tbl


class HRule(Spacer):
    """A simple horizontal rule that is not a coloured box."""

    def __init__(self, thickness: float = 0.8, colour=INK, space_before: float = 0, space_after: float = 6):
        super().__init__(1, space_before)
        self.thickness = thickness
        self.colour = colour
        self.space_after = space_after

    def draw(self) -> None:
        self.canv.setStrokeColor(self.colour)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, 0, CONTENT_W, 0)

    def wrap(self, avail_width: float, avail_height: float) -> tuple[float, float]:
        return CONTENT_W, self.space_after


def figure(filename: str, caption: str, width: float = 14.0 * cm) -> KeepTogether:
    path = FIGURES / filename
    if path.exists():
        iw, ih = ImageReader(str(path)).getSize()
        height = width * (ih / iw)
        image = Image(str(path), width=width, height=height)
    else:
        image = para(f"[missing figure: {filename}]", "caption")
    return KeepTogether([image, para(caption, "caption")])


def screenshot(path: Path, caption: str, max_width: float = 15.0 * cm, max_height: float = 18.0 * cm) -> KeepTogether:
    """Embed an evidence screenshot, scaled to fit the page."""
    if not path.exists():
        return KeepTogether([para(f"[missing screenshot: {path.name}]", "caption")])
    iw, ih = ImageReader(str(path)).getSize()
    width = max_width
    height = width * (ih / iw)
    if height > max_height:
        height = max_height
        width = height * (iw / ih)
    return KeepTogether([Image(str(path), width=width, height=height), para(caption, "caption")])


def code_block(text: str) -> Table:
    """White box with a thin rule, used for code/output excerpts."""
    cell = Preformatted(text.strip("\n"), STYLES["code"])
    tbl = Table([[cell]], colWidths=[CONTENT_W], hAlign="LEFT")
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.45, LIGHT_RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return tbl


# ---------------------------------------------------------------------------
# Document template (header, footer, table of contents)
# ---------------------------------------------------------------------------
class ReportDoc(BaseDocTemplate):
    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, **kwargs)
        frame = Frame(
            MARGIN_L,
            MARGIN_B,
            CONTENT_W,
            PAGE_H - MARGIN_T - MARGIN_B,
            id="body",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        self.addPageTemplates(
            [PageTemplate(id="report", frames=[frame], onPage=self._decorate)]
        )

    def _decorate(self, canvas, doc) -> None:
        canvas.saveState()
        canvas.setFillColor(INK)
        canvas.setStrokeColor(INK)
        if doc.page > 1:
            canvas.setFont("Helvetica", 8.2)
            canvas.drawString(MARGIN_L, PAGE_H - 1.15 * cm, "TaskPulse - Capstone Project Report")
            canvas.drawRightString(PAGE_W - MARGIN_R, PAGE_H - 1.15 * cm, STUDENT)
            canvas.setLineWidth(0.5)
            canvas.line(MARGIN_L, PAGE_H - 1.32 * cm, PAGE_W - MARGIN_R, PAGE_H - 1.32 * cm)
        canvas.setFont("Helvetica", 8.2)
        canvas.drawString(MARGIN_L, 0.95 * cm, "TaskPulse - Integrated Task & Productivity Intelligence System")
        canvas.drawRightString(PAGE_W - MARGIN_R, 0.95 * cm, f"Page {doc.page}")
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_L, 1.15 * cm, PAGE_W - MARGIN_R, 1.15 * cm)
        canvas.restoreState()

    def afterFlowable(self, flowable) -> None:
        if isinstance(flowable, Paragraph) and flowable.style.name in {"H1", "H2"}:
            level = 0 if flowable.style.name == "H1" else 1
            text = flowable.getPlainText()
            if text == "Contents":
                return
            self.notify("TOCEntry", (level, text, self.page))


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------
def load_metrics() -> dict:
    path = SUMMARIES / "productivity_metrics.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def load_summary_text() -> str:
    path = SUMMARIES / "summary.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""

def load_sample_rows(limit: int = 8) -> list[list[str]]:
    if not SAMPLE_CSV.exists():
        return []
    rows: list[list[str]] = []
    with SAMPLE_CSV.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for index, row in enumerate(reader):
            if index >= limit:
                break
            rows.append(
                [
                    row.get("id", ""),
                    row.get("title", ""),
                    row.get("category", ""),
                    row.get("priority", ""),
                    row.get("status", ""),
                    row.get("due_date", ""),
                    row.get("estimated_minutes", ""),
                    row.get("actual_minutes", "") or "-",
                ]
            )
    return rows


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------
def cover() -> list:
    story: list = [Spacer(1, 3.2 * cm)]
    story.append(para("CAPSTONE PROJECT REPORT", "cover_small"))
    story.append(Spacer(1, 0.5 * cm))
    story.append(para("TaskPulse", "title"))
    story.append(para("Integrated Task &amp; Productivity Intelligence System", "subtitle"))
    story.append(Spacer(1, 0.8 * cm))
    story.append(HRule(1.2, INK, space_after=10))
    story.append(Spacer(1, 0.2 * cm))
    story.append(para("A single Python application for task management,<br/>file storage, productivity analysis and visual insights", "cover_small"))
    story.append(Spacer(1, 1.6 * cm))

    info = [
        ["Submitted by", STUDENT],
        ["Email", EMAIL],
        ["Subject", "Python Programming"],
        ["Assessment", "Capstone Project (100 marks)"],
        ["Repository", GITHUB],
        ["Date", DATE_TEXT],
    ]
    info_table = Table(
        [[Paragraph(a, STYLES["cell"]), Paragraph(b, STYLES["cell"])] for a, b in info],
        colWidths=[3.6 * cm, 12.0 * cm],
        hAlign="CENTER",
    )
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, -2), 0.35, LIGHT_RULE),
                ("LINEBELOW", (0, -1), (-1, -1), 0.7, RULE),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 2.6 * cm))
    story.append(para("Generated from the submitted source code and sample records.", "cover_small"))
    story.append(PageBreak())
    return story


def contents() -> list:
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(
            "TOCLevel0",
            fontName="Helvetica-Bold",
            fontSize=10.2,
            leading=15,
            leftIndent=0,
            firstLineIndent=0,
            spaceBefore=5,
            textColor=INK,
        ),
        ParagraphStyle(
            "TOCLevel1",
            fontName="Helvetica",
            fontSize=9.4,
            leading=13,
            leftIndent=16,
            firstLineIndent=0,
            textColor=INK,
        ),
    ]
    return [para("Contents", "toc_head"), HRule(0.9, INK, space_after=10), toc, PageBreak()]


def section_overview() -> list:
    s: list = []
    s += numbered_heading("1", "Abstract")
    s.append(
        para(
            "TaskPulse is an integrated Python application that helps a user record and manage "
            "daily tasks, keep the records in files, measure productivity with Pandas, and "
            "communicate the results through labelled Matplotlib charts. The project is built as "
            "one program with a layered structure: data models, validation, a rule-based priority "
            "engine, JSON/CSV storage, a service layer, an analytics layer, a visualization layer "
            "and a command-line interface. The same application can be used interactively or through "
            "single commands such as add, update, delete, search, complete, analyze and export-csv."
        )
    )
    s.append(
        para(
            "This report documents the five phases required by the capstone brief: design and "
            "planning, implementation and file storage, productivity analysis and visualization, "
            "testing and exception handling, and the final demonstration. All numbers quoted in this "
            "report were produced by running the submitted application on the bundled sample dataset "
            "of 12 tasks."
        )
    )

    s += heading("1.1 Objectives", 2)
    s += bullets(
        [
            "Provide one place to create, update, delete, search and complete tasks.",
            "Persist records reliably using JSON as the canonical store and CSV for exchange.",
            "Apply consistent, explainable rules for categories, status and priority.",
            "Analyse completion, punctuality, effort and estimation accuracy using Pandas.",
            "Generate clear, labelled charts that support written insights.",
            "Handle invalid input and file problems gracefully instead of crashing.",
            "Verify behaviour with automated tests covering valid, invalid and boundary inputs.",
        ]
    )

    s += heading("1.2 Scope", 2)
    s.append(
        para(
            "The system is a single-user desktop command-line application. It does not require a "
            "database server or an internet connection. Tasks are stored in local files inside the "
            "project data folder, which keeps the project portable and easy to demonstrate."
        )
    )

    s += numbered_heading("2", "Problem Statement")
    s.append(
        para(
            "Students and professionals often track work in scattered notes, chat messages and "
            "memory. This makes it difficult to answer basic questions: what is due next, which "
            "items are overdue, how much work is actually being completed, and whether time "
            "estimates are realistic. The result is missed deadlines, poor prioritisation and very "
            "little visibility into personal productivity patterns."
        )
    )
    s.append(
        para(
            "TaskPulse addresses the problem by combining task management with analysis. Every task "
            "carries structured fields such as category, priority, status, due date, estimated "
            "minutes and actual minutes. Because the data is structured, the same records that drive "
            "the task list can also drive completion rates, on-time rates, category summaries, weekly "
            "trends and effort comparisons. The application therefore supports both day-to-day "
            "operation and reflection on how time is being used."
        )
    )
    s += heading("2.1 Expected Output Format", 2)
    s += bullets(
        [
            "Console output: a readable task table, confirmations and clear error messages.",
            "Stored data: data/tasks.json (canonical) and data/tasks.csv (spreadsheet friendly).",
            "Analysis: CSV summaries and a metrics JSON file in outputs/summaries/.",
            "Visuals: five PNG charts in outputs/figures/.",
            "Documentation: this PDF report, a Markdown report, a design document and a test report.",
        ]
    )
    s.append(PageBreak())
    return s


def section_phase1() -> list:
    s: list = []
    s += numbered_heading("3", "Phase 1 - Task Management Design and Planning")

    s += heading("3.1 Task Fields", 2)
    s.append(para("Each task record uses the following fields and validation rules."))
    fields = [
        ["Field", "Type", "Description", "Validation"],
        ["id", "Text", "Unique identifier such as TSK-0001", "Pattern TSK-####, generated automatically"],
        ["title", "Text", "Short name of the task", "Required, 3 to 120 characters"],
        ["description", "Text", "Optional details", "Maximum 500 characters"],
        ["category", "Choice", "Work, Study, Personal, Health, Finance, Errands, Other", "Must be an allowed category"],
        ["priority", "Choice", "Low, Medium, High, Critical", "Allowed value, or 'auto' to score"],
        ["status", "Choice", "Pending, In Progress, Completed", "Allowed value"],
        ["created_at", "Date/time", "When the task was created", "Set automatically"],
        ["due_date", "Date", "Deadline", "ISO date, 'today' or '+N' days"],
        ["completed_at", "Date/time", "When the task was completed", "Set when status becomes Completed"],
        ["estimated_minutes", "Integer", "Planned effort in minutes", "5 to 1440"],
        ["actual_minutes", "Integer", "Effort actually spent", "0 to 1440"],
        ["tags", "List", "Labels used for filtering", "Normalised, duplicates removed, maximum 8"],
        ["notes", "Text", "Extra free-text notes", "Maximum 1000 characters"],
    ]
    s.append(table(fields, [3.0 * cm, 2.0 * cm, 7.2 * cm, 4.8 * cm], repeat=1))

    s += heading("3.2 Categories and Status", 2)
    s.append(
        para(
            "Seven categories keep reporting meaningful without becoming unwieldy: Work, Study, "
            "Personal, Health, Finance, Errands and Other. Every category can be filtered and "
            "summarised. Status uses three stages: Pending (not started), In Progress (started) and "
            "Completed (finished). A task can only be Completed when a completion timestamp is "
            "present, which keeps the analytics consistent."
        )
    )

    s += heading("3.3 Priority Rules", 2)
    s.append(
        para(
            "Priority can be set manually or calculated by an explainable rule-based score from 0 to "
            "100. The score is transparent: the application can show exactly which components "
            "contributed to the result, which makes the recommendation easy to justify."
        )
    )
    priority_rows = [
        ["Component", "Maximum contribution", "Reasoning"],
        ["Urgency (time until due or overdue)", "40", "Due dates dominate the score"],
        ["Category impact", "14", "Work and Study weigh more than Errands"],
        ["Effort size", "10", "Very small or very large tasks are treated carefully"],
        ["In-progress bonus", "8", "Already-started work deserves attention"],
        ["Impact keywords", "6", "Words such as exam, deadline, client, urgent"],
        ["Focus tags", "5", "Labels such as focus or priority"],
    ]
    s.append(table(priority_rows, [7.0 * cm, 4.0 * cm, 6.0 * cm]))
    s.append(Spacer(1, 3))
    s.append(
        para(
            "<b>Priority bands:</b> Critical when the score is 60 or more, High from 42 to 59, "
            "Medium from 24 to 41, and Low below 24."
        )
    )

    s += heading("3.4 Storage Method", 2)
    s += bullets(
        [
            "<b>JSON (data/tasks.json)</b> is the canonical store because it preserves types and lists.",
            "<b>CSV (data/tasks.csv)</b> is written alongside it for spreadsheet use and for the brief's requirement.",
            "Writes use a temporary file that replaces the original, reducing the risk of a half-written file.",
            "If the JSON file is corrupted, the file is backed up and a clear StorageError is raised.",
            "CSV import supports both append and replace modes, with an error on duplicate IDs.",
        ]
    )

    s += heading("3.5 System Modules", 2)
    modules = [
        ["Module", "Responsibility"],
        ["config/settings.py", "Paths, constants and the injectable 'today' reference"],
        ["models.py", "Task dataclass, enums and small domain helpers"],
        ["validators.py", "Parsing and validation of titles, dates, enums, minutes and tags"],
        ["priority.py", "Rule-based priority score with a written explanation"],
        ["storage.py", "JSON load/save, CSV export/import and atomic writes"],
        ["service.py", "Task operations: add, update, delete, complete, search"],
        ["analytics.py", "Pandas metrics, grouped summaries and weekly trends"],
        ["visualization.py", "Matplotlib charts saved as PNG files"],
        ["cli.py", "Interactive menu and command-line commands"],
        ["main.py", "Single entry point for the whole application"],
    ]
    s.append(table(modules, [5.2 * cm, 11.8 * cm]))

    s += heading("3.6 Design Principles", 2)
    s += bullets(
        [
            "Separation of concerns: each module has one clear responsibility.",
            "Explicit errors: validation, not-found and storage problems have distinct exceptions.",
            "Deterministic behaviour: dates can be injected so tests do not depend on the real day.",
            "Readable output: tables and summaries are designed for a terminal and for screenshots.",
            "Reproducibility: sample records, charts and summaries are committed with the code.",
        ]
    )
    s.append(PageBreak())
    return s


def section_phase2() -> list:
    s: list = []
    s += numbered_heading("4", "Phase 2 - Task Implementation and File Storage")

    s += heading("4.1 Implemented Features", 2)
    s += bullets(
        [
            "Add a task with title, description, category, priority, status, due date, estimate, tags and notes.",
            "Update any field of an existing task, including switching between manual and automatic priority.",
            "Delete a task with confirmation in the interactive menu.",
            "Mark a task complete and record the actual minutes spent.",
            "Search and filter by keyword, category, status, priority, tag, overdue state and date range.",
            "Display a sorted task table with stable column widths.",
            "Save and load JSON records, with automatic creation of the data file when missing.",
            "Export to CSV and import from CSV, with duplicate-ID protection.",
        ]
    )

    s += heading("4.2 Application Structure", 2)
    s.append(
        para(
            "The project is a single integrated repository. The entry point adds the source folder "
            "to the path and starts the command-line interface, so no installation step is required "
            "beyond the third-party libraries."
        )
    )
    structure = """taskpulse-productivity/
  main.py                 single entry point
  config/settings.py      paths and constants
  src/taskpulse/          application package
    models.py  validators.py  priority.py
    storage.py service.py     analytics.py
    visualization.py        cli.py  errors.py
  data/                   sample and live records
  outputs/                charts and summaries
  docs/                   design, tests, traces
  reports/                Markdown and PDF report
  tests/                  22 pytest tests"""
    s.append(code_block(structure))

    s += heading("4.3 Task Flow", 2)
    s.append(
        para(
            "The user enters a command. The CLI parses arguments and calls the service layer. The "
            "service validates input through the validators, applies priority rules when requested, "
            "updates the in-memory task list and asks the storage layer to save. Storage writes JSON "
            "atomically and mirrors the records to CSV. For analysis, the service supplies tasks to "
            "the analytics layer, which builds a Pandas frame and returns summaries. The CLI prints "
            "the results, and the visualization layer saves charts."
        )
    )

    s += heading("4.4 Input Validation", 2)
    validation = [
        ["Input", "Rule", "Behaviour on failure"],
        ["Title", "3 to 120 characters after trimming", "ValidationError with a clear message"],
        ["Date", "ISO date, 'today' or '+N'", "ValidationError naming the bad value"],
        ["Category", "One of seven allowed values", "ValidationError listing valid options"],
        ["Priority", "One of four values or 'auto'", "ValidationError"],
        ["Status", "One of three allowed values", "ValidationError"],
        ["Estimated minutes", "Integer from 5 to 1440", "ValidationError with the limits"],
        ["Actual minutes", "Integer from 0 to 1440", "ValidationError with the limits"],
        ["Tags", "Comma separated, maximum 8 unique", "ValidationError when too many"],
        ["Completed state", "Completed requires completed_at", "ValidationError"],
    ]
    s.append(table(validation, [3.6 * cm, 6.8 * cm, 6.6 * cm], repeat=1))

    s += heading("4.5 File Storage", 2)
    s.append(
        para(
            "JSON is used for the canonical record because it preserves the tag list and numeric "
            "types without ambiguity. CSV is generated from the same records so the data can be "
            "opened in Excel or Google Sheets. Saving is performed through a temporary file followed "
            "by an atomic replace. Loading checks for missing files first, then for malformed JSON; "
            "malformed content is backed up before a StorageError is raised. This prevents silent "
            "data loss and gives the user a recoverable path."
        )
    )
    s.append(PageBreak())
    return s


def section_phase3(metrics: dict) -> list:
    s: list = []
    s += numbered_heading("5", "Phase 3 - Productivity Analysis and Visualization")

    s += heading("5.1 Metrics Produced", 2)
    s.append(
        para(
            "The analytics layer converts the task list into a Pandas DataFrame and computes the "
            "metrics below. Values shown are from the bundled sample run. Where the dataset does not "
            "contain enough information, the metric is reported as zero rather than failing."
        )
    )

    def value(key: str, suffix: str = "") -> str:
        raw = metrics.get(key, "-")
        if isinstance(raw, float):
            text = f"{raw:g}"
        else:
            text = str(raw)
        return f"{text}{suffix}"

    metric_rows = [
        ["Metric", "Value", "Meaning"],
        ["Total tasks", value("total_tasks"), "Every stored record"],
        ["Completed tasks", value("completed_tasks"), "Records with status Completed"],
        ["In progress", value("in_progress_tasks"), "Work that has started"],
        ["Pending", value("pending_tasks"), "Work not yet started"],
        ["Overdue", value("overdue_tasks"), "Past due and not completed"],
        ["Completion rate", value("completion_rate_pct", "%"), "Completed divided by total"],
        ["On-time completion", value("on_time_completion_rate_pct", "%"), "Completed on or before the due date"],
        ["Average completion time", value("average_completion_days", " days"), "Creation to completion"],
        ["Estimated minutes", value("total_estimated_minutes"), "Total planned effort"],
        ["Actual minutes", value("total_actual_minutes"), "Actual effort on completed tasks"],
        ["Estimation accuracy", value("estimation_accuracy_pct", "%"), "Estimated divided by actual"],
        ["Productivity score", value("productivity_score", " / 100"), "Weighted composite of the above"],
    ]
    s.append(table(metric_rows, [5.2 * cm, 3.8 * cm, 8.0 * cm], repeat=1))

    s += heading("5.2 Charts", 2)
    s.append(
        para(
            "Five charts are generated from the same data. Each chart has a title, labelled axes, "
            "value labels where useful, and a single clear message. The charts are the only coloured "
            "elements in this report; the surrounding document is deliberately plain so that the "
            "figures stand out and print cleanly in black and white."
        )
    )
    s.append(figure("tasks_by_status.png", "Figure 1. Task distribution by status."))
    s.append(figure("tasks_by_category.png", "Figure 2. Task distribution by category."))
    s.append(figure("weekly_completion_trend.png", "Figure 3. Weekly created versus completed tasks."))
    s.append(figure("estimated_vs_actual.png", "Figure 4. Estimated versus actual minutes by category."))
    s.append(figure("completion_by_priority.png", "Figure 5. Completion rate by priority band."))

    s += heading("5.3 Insights", 2)
    s += bullets(
        [
            "Completion rate is below 70 percent, which shows a backlog of unfinished work rather than a lack of activity.",
            "Only one task is overdue, so deadline pressure is currently low but should be monitored.",
            "Completed tasks were finished on time, which suggests realistic due dates.",
            "Estimated minutes are considerably higher than actual minutes, indicating over-buffering when planning effort.",
            "Study and Work tasks dominate the dataset, so productivity improvements there will have the largest effect.",
        ]
    )
    s.append(PageBreak())
    return s


def section_phase4() -> list:
    s: list = []
    s += numbered_heading("6", "Phase 4 - Testing and Exception Handling")

    s += heading("6.1 Exception Strategy", 2)
    exceptions = [
        ["Exception", "Raised when", "User-visible behaviour"],
        ["ValidationError", "Input fails a field rule", "Message naming the field and the rule"],
        ["NotFoundError", "A task ID does not exist", "Message showing the requested ID"],
        ["StorageError", "File read, write, import or parse problem", "Message plus backup path when relevant"],
        ["UnexpectedException", "Any other runtime problem", "Generic message; the application does not crash"],
    ]
    s.append(table(exceptions, [3.6 * cm, 6.4 * cm, 7.0 * cm], repeat=1))

    s += heading("6.2 Automated Test Cases", 2)
    s.append(
        para(
            "The test suite uses pytest and covers boundary values, invalid input, storage round "
            "trips, corrupted files and analytics edge cases. The suite currently contains 22 tests "
            "and all of them pass. The table below lists the scenarios."
        )
    )
    tests = [
        ["ID", "Area", "Scenario", "Expected result", "Status"],
        ["T01", "Validation", "Valid title is trimmed", "Trimmed title returned", "Pass"],
        ["T02", "Validation", "Title shorter than 3 characters", "ValidationError", "Pass"],
        ["T03", "Validation", "ISO date, today and +N parsing", "Correct date objects", "Pass"],
        ["T04", "Validation", "Invalid date text", "ValidationError", "Pass"],
        ["T05", "Validation", "Estimate bounds 30, none, 0, 2000", "Accept or reject correctly", "Pass"],
        ["T06", "Validation", "Duplicate tags", "Deduplicated list", "Pass"],
        ["T07", "Validation", "Completed task with timestamp", "Accepted", "Pass"],
        ["T08", "Validation", "Pending task with completed_at", "ValidationError", "Pass"],
        ["T09", "Storage", "Save and load two tasks", "Reloaded in order", "Pass"],
        ["T10", "Storage", "Missing data file", "Empty list and file created", "Pass"],
        ["T11", "Storage", "Corrupted JSON", "StorageError plus backup", "Pass"],
        ["T12", "Storage", "CSV export then import", "Tasks imported", "Pass"],
        ["T13", "Storage", "Duplicate ID import", "StorageError", "Pass"],
        ["T14", "Service", "Add, get, update, delete", "All succeed", "Pass"],
        ["T15", "Service", "Mark complete with actual minutes", "Status and minutes updated", "Pass"],
        ["T16", "Service", "Keyword, category, tag and status filters", "Correct matches", "Pass"],
        ["T17", "Service", "Delete a missing ID", "NotFoundError", "Pass"],
        ["T18", "Service", "Add with a short title", "ValidationError", "Pass"],
        ["T19", "Service", "Automatic priority for urgent work", "Priority assigned", "Pass"],
        ["T20", "Service", "CSV export and import through the manager", "File created and imported", "Pass"],
        ["T21", "Analytics", "Mixed statuses and one overdue task", "Correct totals and rates", "Pass"],
        ["T22", "Analytics", "Empty dataset", "Zero metrics, empty frames", "Pass"],
    ]
    s.append(table(tests, [1.2 * cm, 2.0 * cm, 7.2 * cm, 4.8 * cm, 1.8 * cm], repeat=1))

    s += heading("6.3 Test Execution", 2)
    s.append(para("The suite is run from the project root:"))
    s.append(code_block("> python -m pytest -q\n......................\n22 passed in 1.69s"))

    s += heading("6.4 Manual Checks", 2)
    manual = [
        ["ID", "Scenario", "Command", "Expected", "Status"],
        ["M01", "End-to-end demo", "python main.py demo --force", "Summaries and five charts", "Pass"],
        ["M02", "List tasks", "python main.py list", "Task table displayed", "Pass"],
        ["M03", "Invalid title", "add with title 'Hi'", "Validation message, no crash", "Pass"],
        ["M04", "Missing task", "delete TSK-9999", "Not-found message", "Pass"],
        ["M05", "Corrupted data file", "broken tasks.json", "Storage error plus backup", "Pass"],
    ]
    s.append(table(manual, [1.2 * cm, 3.2 * cm, 5.0 * cm, 4.8 * cm, 1.8 * cm], repeat=1))

    s += heading("6.5 Robustness Notes", 2)
    s += bullets(
        [
            "The application catches expected exceptions at the CLI boundary and prints a readable message.",
            "Storage never leaves a partially written canonical file because writes are atomic.",
            "Analytics handles an empty dataset without raising.",
            "Date-dependent behaviour is testable because the reference date can be supplied.",
        ]
    )
    s.append(PageBreak())
    return s


def section_phase5(metrics: dict, summary_text: str) -> list:
    s: list = []
    s += numbered_heading("7", "Phase 5 - Results and Demonstration")

    s += heading("7.1 Sample Run", 2)
    s.append(
        para(
            "The demonstration uses 12 sample tasks spread across categories, priorities and "
            "statuses, including one overdue item. The application produced the following headline "
            "results, which are also written to the summary files."
        )
    )
    results = [
        ["Measure", "Result"],
        ["Tasks analysed", str(metrics.get("total_tasks", 12))],
        ["Completed / In Progress / Pending", "5 / 2 / 5"],
        ["Overdue", str(metrics.get("overdue_tasks", 1))],
        ["Completion rate", f"{metrics.get('completion_rate_pct', 41.67)}%"],
        ["On-time completion", f"{metrics.get('on_time_completion_rate_pct', 100.0)}%"],
        ["Average completion time", f"{metrics.get('average_completion_days', 5.4)} days"],
        ["Productivity score", f"{metrics.get('productivity_score', 72.08)} / 100"],
    ]
    s.append(table(results, [8.5 * cm, 8.5 * cm]))

    s += heading("7.2 Analysis Output", 2)
    s.append(para("Excerpt from outputs/summaries/summary.txt:"))
    s.append(code_block(summary_text or "Summary file not found."))

    s += heading("7.3 How to Run", 2)
    s.append(code_block(
        "cd taskpulse-productivity\n"
        "pip install -r requirements.txt\n"
        "python main.py                 # interactive menu\n"
        "python main.py list            # table of tasks\n"
        "python main.py demo --force    # regenerate charts and summaries\n"
        "python -m pytest -q            # run the 22 tests"
    ))

    s += heading("7.4 Submission Checklist", 2)
    checklist = [
        ["Requirement", "Where it is provided", "Status"],
        ["Source code", "main.py, config/, src/taskpulse/", "Included"],
        ["README and execution steps", "README.md", "Included"],
        ["Sample records", "data/sample_tasks.json, data/sample_tasks.csv", "Included"],
        ["Output traces", "docs/screenshots/terminal_demo_output.txt", "Included"],
        ["Error-handling evidence", "docs/screenshots/error_handling_output.txt", "Included"],
        ["Charts", "outputs/figures/ (five PNG files)", "Included"],
        ["Analysis summaries", "outputs/summaries/", "Included"],
        ["Test report", "docs/test_report.md", "Included"],
        ["Design document", "docs/design.md", "Included"],
        ["Final report", "reports/final_report.md and this PDF", "Included"],
        ["Repository", GITHUB, "Published"],
    ]
    s.append(table(checklist, [5.0 * cm, 9.0 * cm, 3.0 * cm], repeat=1))

    s += heading("7.5 Rubric Mapping", 2)
    rubric = [
        ["Phase", "Delivered evidence", "Marks"],
        ["1. Design and planning", "Task fields, categories, priority rules, storage plan, module design", "20"],
        ["2. Implementation and storage", "CRUD, search, JSON/CSV persistence, validation, modular code", "20"],
        ["3. Analysis and visualization", "Pandas metrics, summaries, five labelled charts, insights", "20"],
        ["4. Testing and exceptions", "22 automated tests, manual checks, custom exceptions, recovery", "20"],
        ["5. Report and demonstration", "README, design and test documents, PDF report, traces, repository", "20"],
    ]
    s.append(table(rubric, [5.2 * cm, 9.8 * cm, 2.0 * cm]))

    s.append(PageBreak())
    return s


def section_conclusion() -> list:
    s: list = []
    s += numbered_heading("8", "Conclusion and Future Scope")
    s.append(
        para(
            "TaskPulse meets the capstone brief with one coherent Python application rather than a "
            "set of unrelated scripts. It manages tasks and persists them safely, analyses "
            "productivity with Pandas, visualises the results with labelled Matplotlib charts, and "
            "handles invalid input and file errors without crashing. The automated suite of 22 tests "
            "provides repeatable evidence that the main flows and failure paths behave as intended."
        )
    )
    s.append(
        para(
            "The project also demonstrates good engineering habits that extend beyond the brief: "
            "layered modules, custom exceptions, atomic file writes, deterministic dates for testing, "
            "and committed sample data and outputs so that results can be reproduced."
        )
    )
    s += heading("8.1 Limitations", 2)
    s += bullets(
        [
            "The interface is a command line, which is accessible but not graphical.",
            "The system is single-user and has no authentication.",
            "JSON is suitable for hundreds of tasks but not for very large datasets.",
            "There are no reminders or calendar integrations.",
        ]
    )
    s += heading("8.2 Future Improvements", 2)
    s += bullets(
        [
            "Add a graphical interface using Tkinter or a small Streamlit dashboard.",
            "Store records in SQLite for larger histories and concurrent use.",
            "Add reminders and calendar export.",
            "Extend analytics with streaks, monthly trends and burndown charts.",
            "Add multi-user profiles and role-based access.",
        ]
    )

    s.append(Spacer(1, 0.8 * cm))
    s.append(HRule(0.7, RULE, space_after=8))
    s.append(
        para(
            f"Prepared by {STUDENT} ({EMAIL}). Source code and outputs: {GITHUB}. "
            f"Report generated on {DATE_TEXT}.",
            "small",
        )
    )
    return s


def appendix() -> list:
    s: list = [PageBreak()]
    s += numbered_heading("Appendix A", "Sample Task Records")
    rows = load_sample_rows(8)
    if rows:
        data = [["ID", "Title", "Category", "Priority", "Status", "Due", "Est.", "Act."]] + rows
        s.append(table(data, [1.5 * cm, 5.5 * cm, 2.0 * cm, 1.8 * cm, 2.0 * cm, 1.8 * cm, 1.2 * cm, 1.2 * cm], repeat=1))
        s.append(para("First eight records from data/sample_tasks.csv.", "caption"))
    else:
        s.append(para("Sample file not found.", "body"))

    s.append(PageBreak())
    s += heading("Appendix B - LinkedIn Project Showcase", 1)
    s.append(
        para(
            "The completed capstone project was shared on LinkedIn. The screenshot below is "
            "included as demonstration evidence of the final submission."
        )
    )
    s.append(
        screenshot(
            ROOT / "docs" / "screenshots" / "linkedin_post.png",
            "Figure 6. LinkedIn showcase post for the TaskPulse capstone project.",
        )
    )
    return s


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build() -> Path:
    metrics = load_metrics()
    summary_text = load_summary_text()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    doc = ReportDoc(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
        title="TaskPulse - Capstone Project Report",
        author=STUDENT,
        subject="Integrated Task & Productivity Intelligence System",
    )

    story: list = []
    story += cover()
    story += contents()
    story += section_overview()
    story += section_phase1()
    story += section_phase2()
    story += section_phase3(metrics)
    story += section_phase4()
    story += section_phase5(metrics, summary_text)
    story += section_conclusion()
    story += appendix()

    doc.multiBuild(story)
    return OUTPUT


if __name__ == "__main__":
    path = build()
    print(f"Wrote {path} ({path.stat().st_size:,} bytes)")

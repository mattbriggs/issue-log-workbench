"""Export service — Strategy pattern for CSV, XLSX, and Markdown exports."""
from __future__ import annotations

import csv
import io
import logging
from abc import ABC, abstractmethod

import openpyxl
from openpyxl.styles import Font, PatternFill

from issue_workbench.domain.models import Issue

logger = logging.getLogger(__name__)

# Headers included in tabular exports
_EXPORT_HEADERS = [
    "id",
    "title",
    "category",
    "status",
    "priority",
    "issue_type",
    "description",
    "example",
    "comment",
    "source_file",
    "source_row",
    "created_at",
    "updated_at",
    "resolved_at",
]


def _issue_row(issue: Issue) -> list[str]:
    """Convert an Issue to a list of string values for export.

    Args:
        issue: The Issue ORM object.

    Returns:
        Ordered list of string values matching _EXPORT_HEADERS.
    """
    return [
        str(issue.id),
        issue.title or "",
        issue.category or "",
        issue.status or "",
        issue.priority or "",
        issue.issue_type or "",
        issue.description or "",
        issue.example or "",
        issue.comment or "",
        issue.source_file or "",
        str(issue.source_row) if issue.source_row else "",
        issue.created_at.isoformat() if issue.created_at else "",
        issue.updated_at.isoformat() if issue.updated_at else "",
        issue.resolved_at.isoformat() if issue.resolved_at else "",
    ]


# ---------------------------------------------------------------------------
# Strategy interface
# ---------------------------------------------------------------------------


class ExportStrategy(ABC):
    """Abstract base class for issue export strategies."""

    @abstractmethod
    def export(self, issues: list[Issue]) -> tuple[bytes, str]:
        """Export issues to bytes.

        Args:
            issues: The list of Issue objects to export.

        Returns:
            Tuple of (file_bytes, media_type).
        """


# ---------------------------------------------------------------------------
# CSV strategy
# ---------------------------------------------------------------------------


class CSVExportStrategy(ExportStrategy):
    """Export issues to a UTF-8 CSV file."""

    def export(self, issues: list[Issue]) -> tuple[bytes, str]:
        """Serialise issues to CSV bytes.

        Args:
            issues: Issues to export.

        Returns:
            Tuple of (csv_bytes, 'text/csv').
        """
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(_EXPORT_HEADERS)
        for issue in issues:
            writer.writerow(_issue_row(issue))
        return buf.getvalue().encode("utf-8"), "text/csv"


# ---------------------------------------------------------------------------
# XLSX strategy
# ---------------------------------------------------------------------------


class XLSXExportStrategy(ExportStrategy):
    """Export issues to an XLSX workbook using openpyxl."""

    def export(self, issues: list[Issue]) -> tuple[bytes, str]:
        """Serialise issues to XLSX bytes.

        Args:
            issues: Issues to export.

        Returns:
            Tuple of (xlsx_bytes, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet').
        """
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Issues"

        # Header row with bold styling
        header_font = Font(bold=True)
        header_fill = PatternFill(
            start_color="4472C4", end_color="4472C4", fill_type="solid"
        )
        ws.append(_EXPORT_HEADERS)
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill

        for issue in issues:
            ws.append(_issue_row(issue))

        # Auto-size columns (approximate)
        for col in ws.columns:
            max_len = max(
                (len(str(cell.value)) if cell.value else 0 for cell in col), default=0
            )
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 60)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return (
            buf.read(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


# ---------------------------------------------------------------------------
# Markdown strategy
# ---------------------------------------------------------------------------


class MarkdownExportStrategy(ExportStrategy):
    """Export issues to a Markdown report with a summary table and per-issue sections."""

    def export(self, issues: list[Issue]) -> tuple[bytes, str]:
        """Serialise issues to Markdown bytes.

        Args:
            issues: Issues to export.

        Returns:
            Tuple of (markdown_bytes, 'text/markdown').
        """
        lines: list[str] = []
        lines.append("# Issue Log Export\n")
        lines.append(f"Total issues: {len(issues)}\n")

        # Summary table
        lines.append(
            "| ID | Title | Category | Status | Priority | Type |"
        )
        lines.append("|---|---|---|---|---|---|")
        for issue in issues:
            row = (
                f"| {issue.id} "
                f"| {self._esc(issue.title)} "
                f"| {self._esc(issue.category or '')} "
                f"| {issue.status} "
                f"| {issue.priority} "
                f"| {issue.issue_type} |"
            )
            lines.append(row)

        lines.append("")

        # Per-issue detail sections
        for issue in issues:
            lines.append(f"---\n")
            lines.append(f"## [{issue.id}] {issue.title}\n")
            lines.append(
                f"**Status:** {issue.status} | "
                f"**Priority:** {issue.priority} | "
                f"**Type:** {issue.issue_type} | "
                f"**Category:** {issue.category or 'N/A'}\n"
            )

            if issue.description:
                lines.append(f"### Description\n")
                lines.append(f"{issue.description}\n")

            if issue.example:
                lines.append(f"### Example\n")
                lines.append(f"{issue.example}\n")

            if issue.comment:
                lines.append(f"### Comment\n")
                lines.append(f"{issue.comment}\n")

            if issue.markdown_notes:
                lines.append(f"### Notes\n")
                lines.append(f"{issue.markdown_notes}\n")

            if issue.decisions:
                lines.append(f"### Decisions\n")
                for d in issue.decisions:
                    lines.append(f"- **{d.decided_at.date()}**: {d.decision}")
                    if d.rationale:
                        lines.append(f"  - *Rationale:* {d.rationale}")
                lines.append("")

            if issue.action_items:
                lines.append(f"### Next Actions\n")
                for a in issue.action_items:
                    due = f" (due {a.due_date})" if a.due_date else ""
                    owner = f" [{a.owner}]" if a.owner else ""
                    lines.append(f"- [{a.status}]{owner} {a.title}{due}")
                lines.append("")

            lines.append("")

        return "\n".join(lines).encode("utf-8"), "text/markdown"

    @staticmethod
    def _esc(text: str) -> str:
        """Escape pipe characters in Markdown table cells.

        Args:
            text: Cell content.

        Returns:
            Escaped string safe for use in a Markdown table.
        """
        return text.replace("|", "\\|")


# ---------------------------------------------------------------------------
# Export service (context)
# ---------------------------------------------------------------------------


class ExportService:
    """Service that delegates issue export to the appropriate strategy.

    Attributes:
        _strategies: Mapping from format name to ExportStrategy instance.
    """

    _strategies: dict[str, ExportStrategy] = {
        "csv": CSVExportStrategy(),
        "xlsx": XLSXExportStrategy(),
        "markdown": MarkdownExportStrategy(),
    }

    def export(self, issues: list[Issue], format: str) -> tuple[bytes, str]:
        """Export issues using the named format strategy.

        Args:
            issues: The issues to export.
            format: One of 'csv', 'xlsx', 'markdown'.

        Returns:
            Tuple of (file_bytes, media_type).

        Raises:
            ValueError: If format is not supported.
        """
        strategy = self._strategies.get(format.lower())
        if strategy is None:
            supported = list(self._strategies.keys())
            raise ValueError(
                f"Unsupported export format {format!r}. Supported: {supported}"
            )
        logger.info("Exporting %d issues as %s", len(issues), format)
        return strategy.export(issues)

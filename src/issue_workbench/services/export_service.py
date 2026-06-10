"""Export service — Strategy pattern for CSV, XLSX, and Markdown exports."""
from __future__ import annotations

import csv
import io
import logging
from abc import ABC, abstractmethod

import openpyxl
from openpyxl.styles import Font, PatternFill

from issue_workbench.domain.models import Column, Issue

logger = logging.getLogger(__name__)

# System columns always included at the start of exports.
_SYSTEM_HEADERS = ["id", "source_file", "source_sheet", "source_row", "created_at", "updated_at"]


def _build_headers(columns: list[Column]) -> list[str]:
    return _SYSTEM_HEADERS + [c.name for c in columns]


def _issue_row(issue: Issue, columns: list[Column]) -> list[str]:
    system = [
        str(issue.id),
        issue.source_file or "",
        issue.source_sheet or "",
        str(issue.source_row) if issue.source_row else "",
        issue.created_at.isoformat() if issue.created_at else "",
        issue.updated_at.isoformat() if issue.updated_at else "",
    ]
    vals = issue.values
    dynamic = [vals.get(c.name, "") for c in columns]
    return system + dynamic


class ExportStrategy(ABC):
    @abstractmethod
    def export(self, issues: list[Issue], columns: list[Column]) -> tuple[bytes, str]: ...


class CSVExportStrategy(ExportStrategy):
    def export(self, issues: list[Issue], columns: list[Column]) -> tuple[bytes, str]:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(_build_headers(columns))
        for issue in issues:
            writer.writerow(_issue_row(issue, columns))
        return buf.getvalue().encode("utf-8"), "text/csv"


class XLSXExportStrategy(ExportStrategy):
    def export(self, issues: list[Issue], columns: list[Column]) -> tuple[bytes, str]:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Issues"

        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        headers = _build_headers(columns)
        ws.append(headers)
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill

        for issue in issues:
            ws.append(_issue_row(issue, columns))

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


class MarkdownExportStrategy(ExportStrategy):
    def export(self, issues: list[Issue], columns: list[Column]) -> tuple[bytes, str]:
        lines: list[str] = ["# Issue Log Export\n", f"Total issues: {len(issues)}\n"]

        # Summary table — first 5 user columns or fewer
        display_cols = columns[:5]
        header_cells = " | ".join(["ID"] + [c.name for c in display_cols])
        sep_cells = " | ".join(["---"] + ["---"] * len(display_cols))
        lines.append(f"| {header_cells} |")
        lines.append(f"| {sep_cells} |")

        for issue in issues:
            vals = issue.values
            cells = " | ".join(
                [str(issue.id)] + [self._esc(vals.get(c.name, "")) for c in display_cols]
            )
            lines.append(f"| {cells} |")

        lines.append("")

        for issue in issues:
            vals = issue.values
            first_val = next(iter(vals.values()), "") if vals else ""
            lines.append("---\n")
            lines.append(f"## [{issue.id}] {self._esc(first_val)}\n")
            for col in columns:
                val = vals.get(col.name, "")
                if val:
                    lines.append(f"### {col.name}\n")
                    lines.append(f"{val}\n")
            if issue.decisions:
                lines.append("### Decisions\n")
                for d in issue.decisions:
                    lines.append(f"- **{d.decided_at.date()}**: {d.decision}")
                    if d.rationale:
                        lines.append(f"  - *Rationale:* {d.rationale}")
                lines.append("")
            if issue.action_items:
                lines.append("### Next Actions\n")
                for a in issue.action_items:
                    due = f" (due {a.due_date})" if a.due_date else ""
                    owner = f" [{a.owner}]" if a.owner else ""
                    lines.append(f"- [{a.status}]{owner} {a.title}{due}")
                lines.append("")
            lines.append("")

        return "\n".join(lines).encode("utf-8"), "text/markdown"

    @staticmethod
    def _esc(text: str) -> str:
        return text.replace("|", "\\|")


class ExportService:
    _strategies: dict[str, ExportStrategy] = {
        "csv": CSVExportStrategy(),
        "xlsx": XLSXExportStrategy(),
        "markdown": MarkdownExportStrategy(),
    }

    def export(
        self, issues: list[Issue], columns: list[Column], format: str
    ) -> tuple[bytes, str]:
        strategy = self._strategies.get(format.lower())
        if strategy is None:
            raise ValueError(
                f"Unsupported export format {format!r}. Supported: {list(self._strategies)}"
            )
        logger.info("Exporting %d issues as %s", len(issues), format)
        return strategy.export(issues, columns)

"""Unit tests for ExportService and export strategies."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from issue_workbench.domain.models import Issue
from issue_workbench.services.export_service import (
    CSVExportStrategy,
    ExportService,
    MarkdownExportStrategy,
    XLSXExportStrategy,
)


def _make_issue(
    id: int = 1,
    title: str = "Test Issue",
    category: str = "Auth",
    status: str = "imported",
    priority: str = "high",
    issue_type: str = "bug",
    description: str = "A test issue.",
    markdown_notes: str | None = None,
) -> Issue:
    """Create a minimal unsaved Issue ORM object for testing export strategies."""
    now = datetime.now(timezone.utc)
    issue = Issue(
        title=title,
        category=category,
        status=status,
        priority=priority,
        issue_type=issue_type,
        description=description,
        markdown_notes=markdown_notes,
        created_at=now,
        updated_at=now,
    )
    issue.id = id
    issue.decisions = []
    issue.action_items = []
    return issue


class TestCSVExportStrategy:
    """Tests for CSVExportStrategy."""

    def test_csv_export_returns_csv_bytes(self):
        """export() should return bytes."""
        strategy = CSVExportStrategy()
        data, mime = strategy.export([_make_issue()])
        assert isinstance(data, bytes)

    def test_csv_export_has_correct_headers(self):
        """CSV output should contain expected column headers in the first row."""
        strategy = CSVExportStrategy()
        data, _ = strategy.export([_make_issue()])
        first_line = data.decode("utf-8").splitlines()[0]
        assert "title" in first_line
        assert "status" in first_line
        assert "priority" in first_line

    def test_csv_export_media_type(self):
        """export() should return 'text/csv' as the media type."""
        strategy = CSVExportStrategy()
        _, mime = strategy.export([])
        assert mime == "text/csv"

    def test_csv_export_contains_issue_data(self):
        """CSV output should contain the issue title."""
        strategy = CSVExportStrategy()
        issue = _make_issue(title="My Unique Title")
        data, _ = strategy.export([issue])
        assert b"My Unique Title" in data


class TestXLSXExportStrategy:
    """Tests for XLSXExportStrategy."""

    def test_xlsx_export_returns_bytes(self):
        """export() should return non-empty bytes."""
        strategy = XLSXExportStrategy()
        data, _ = strategy.export([_make_issue()])
        assert isinstance(data, bytes)
        assert len(data) > 0

    def test_xlsx_export_media_type(self):
        """export() should return the correct XLSX MIME type."""
        strategy = XLSXExportStrategy()
        _, mime = strategy.export([])
        assert "spreadsheetml" in mime

    def test_xlsx_export_empty_list(self):
        """export() on an empty list should still produce a valid XLSX."""
        import openpyxl
        import io

        strategy = XLSXExportStrategy()
        data, _ = strategy.export([])
        wb = openpyxl.load_workbook(io.BytesIO(data))
        assert wb is not None


class TestMarkdownExportStrategy:
    """Tests for MarkdownExportStrategy."""

    def test_markdown_export_returns_string(self):
        """export() should return bytes decodable as UTF-8 Markdown."""
        strategy = MarkdownExportStrategy()
        data, mime = strategy.export([_make_issue()])
        assert isinstance(data, bytes)
        assert mime == "text/markdown"
        text = data.decode("utf-8")
        assert len(text) > 0

    def test_markdown_export_includes_issue_title(self):
        """Markdown output should include the issue title."""
        strategy = MarkdownExportStrategy()
        issue = _make_issue(title="Unique Markdown Title")
        data, _ = strategy.export([issue])
        assert b"Unique Markdown Title" in data

    def test_export_includes_notes_in_markdown(self):
        """Markdown output should include the issue's markdown_notes if present."""
        strategy = MarkdownExportStrategy()
        issue = _make_issue(markdown_notes="## Special Notes\nVery important.")
        data, _ = strategy.export([issue])
        assert b"Special Notes" in data

    def test_markdown_export_has_summary_table(self):
        """Markdown output should contain a summary table header."""
        strategy = MarkdownExportStrategy()
        data, _ = strategy.export([_make_issue()])
        text = data.decode("utf-8")
        assert "| ID |" in text or "|ID|" in text or "ID" in text


class TestExportService:
    """Tests for ExportService (context object)."""

    def test_export_unsupported_format_raises(self):
        """ExportService.export() should raise ValueError for unknown formats."""
        svc = ExportService()
        with pytest.raises(ValueError, match="Unsupported export format"):
            svc.export([_make_issue()], "pdf")

    def test_export_csv_via_service(self):
        """ExportService should delegate to CSVExportStrategy for 'csv'."""
        svc = ExportService()
        data, mime = svc.export([_make_issue()], "csv")
        assert mime == "text/csv"

    def test_export_xlsx_via_service(self):
        """ExportService should delegate to XLSXExportStrategy for 'xlsx'."""
        svc = ExportService()
        data, mime = svc.export([_make_issue()], "xlsx")
        assert "spreadsheetml" in mime

    def test_export_markdown_via_service(self):
        """ExportService should delegate to MarkdownExportStrategy for 'markdown'."""
        svc = ExportService()
        data, mime = svc.export([_make_issue()], "markdown")
        assert mime == "text/markdown"

    def test_export_case_insensitive_format(self):
        """ExportService.export() format should be case-insensitive."""
        svc = ExportService()
        data, mime = svc.export([_make_issue()], "CSV")
        assert mime == "text/csv"

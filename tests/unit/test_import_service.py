"""Unit tests for the import service."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from issue_workbench.domain.enums import IssueStatus, Priority
from issue_workbench.domain.schemas import ImportOptions
from issue_workbench.infrastructure.repositories import (
    SQLAlchemyIssueRepository,
    SQLAlchemySourceRecordRepository,
)
from issue_workbench.services.import_service import (
    CSVParser,
    ImportService,
    ParserFactory,
    XLSXParser,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_service(db_session):
    """Build an ImportService backed by the test in-memory session."""
    return ImportService(
        issue_repo=SQLAlchemyIssueRepository(db_session),
        source_repo=SQLAlchemySourceRecordRepository(db_session),
    )


# ---------------------------------------------------------------------------
# Parser tests
# ---------------------------------------------------------------------------


class TestCSVParser:
    """Tests for CSVParser."""

    def test_csv_parser_returns_headers_and_rows(self, tmp_path):
        """CSVParser.parse() should return the headers list and one dict per data row."""
        f = tmp_path / "test.csv"
        f.write_text("title,category\nLogin Bug,Auth\nSlow Load,Perf\n")
        parser = CSVParser()
        headers, rows = parser.parse(f)
        assert headers == ["title", "category"]
        assert len(rows) == 2
        assert rows[0]["title"] == "Login Bug"
        assert rows[1]["category"] == "Perf"

    def test_csv_parser_handles_empty_file(self, tmp_path):
        """CSVParser.parse() on an empty file should return empty lists."""
        f = tmp_path / "empty.csv"
        f.write_text("")
        parser = CSVParser()
        headers, rows = parser.parse(f)
        assert headers == []
        assert rows == []

    def test_csv_parser_handles_bom(self, tmp_path):
        """CSVParser should handle UTF-8 BOM-encoded files."""
        f = tmp_path / "bom.csv"
        f.write_bytes(b"\xef\xbb\xbftitle,category\nBug,Auth\n")
        parser = CSVParser()
        headers, rows = parser.parse(f)
        assert "title" in headers


class TestXLSXParser:
    """Tests for XLSXParser."""

    def test_xlsx_parser_unsupported_extension_via_factory(self, tmp_path):
        """ParserFactory.create() should raise ValueError for .txt files."""
        f = tmp_path / "data.txt"
        f.write_text("hello")
        with pytest.raises(ValueError, match="Unsupported file extension"):
            ParserFactory.create(f)

    def test_parser_factory_csv(self, tmp_path):
        """ParserFactory.create() should return a CSVParser for .csv files."""
        f = tmp_path / "data.csv"
        f.write_text("a,b\n1,2\n")
        parser = ParserFactory.create(f)
        assert isinstance(parser, CSVParser)

    def test_parser_factory_xlsx(self, tmp_path):
        """ParserFactory.create() should return an XLSXParser for .xlsx files."""
        import openpyxl
        wb = openpyxl.Workbook()
        f = tmp_path / "data.xlsx"
        wb.save(str(f))
        parser = ParserFactory.create(f)
        assert isinstance(parser, XLSXParser)

    def test_parser_factory_unknown_raises(self, tmp_path):
        """ParserFactory.create() raises ValueError for unknown extensions."""
        f = tmp_path / "data.json"
        f.write_text("{}")
        with pytest.raises(ValueError):
            ParserFactory.create(f)


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------


class TestNormalisationHelpers:
    """Tests for ImportService normalisation methods."""

    def _svc(self, db_session):
        return make_service(db_session)

    def test_normalize_status_known_values(self, db_session):
        """Known status strings should map to correct IssueStatus values."""
        svc = self._svc(db_session)
        assert svc._normalize_status("open") == IssueStatus.IMPORTED
        assert svc._normalize_status("closed") == IssueStatus.CLOSED
        assert svc._normalize_status("triaged") == IssueStatus.TRIAGED
        assert svc._normalize_status("in_review") == IssueStatus.IN_REVIEW

    def test_normalize_status_empty_defaults_imported(self, db_session):
        """Empty status should default to IMPORTED."""
        svc = self._svc(db_session)
        assert svc._normalize_status("") == IssueStatus.IMPORTED

    def test_normalize_priority_fallback_unknown(self, db_session):
        """Unrecognised priority strings should fall back to UNKNOWN."""
        svc = self._svc(db_session)
        assert svc._normalize_priority("gibberish") == Priority.UNKNOWN
        assert svc._normalize_priority("") == Priority.UNKNOWN

    def test_normalize_priority_known_values(self, db_session):
        """Known priority strings should map to correct Priority values."""
        svc = self._svc(db_session)
        assert svc._normalize_priority("high") == Priority.HIGH
        assert svc._normalize_priority("p0") == Priority.CRITICAL
        assert svc._normalize_priority("blocker") == Priority.CRITICAL


# ---------------------------------------------------------------------------
# Import service integration with in-memory DB
# ---------------------------------------------------------------------------


class TestImportService:
    """Integration-style tests using in-memory SQLite sessions."""

    def test_import_csv_creates_issues(self, db_session, tmp_path):
        """import_file() should create one Issue per non-empty data row."""
        f = tmp_path / "issues.csv"
        f.write_text(
            "title,category,status,priority\n"
            "Bug One,Auth,open,high\n"
            "Bug Two,Perf,open,medium\n"
        )
        svc = make_service(db_session)
        result = svc.import_file(f, ImportOptions(filename="issues.csv"))
        assert result.created_count == 2
        assert result.skipped_count == 0

    def test_import_warns_on_duplicate(self, db_session, tmp_path):
        """Importing a row with a title that already exists should add a warning."""
        f = tmp_path / "issues.csv"
        f.write_text("title,category\nDuplicate Issue,Auth\n")
        svc = make_service(db_session)
        # First import
        svc.import_file(f, ImportOptions(filename="issues.csv"))
        # Second import of same file
        result = svc.import_file(f, ImportOptions(filename="issues.csv"))
        assert any("duplicate" in w.lower() for w in result.warnings)

    def test_import_skips_empty_rows(self, db_session, tmp_path):
        """Rows where all fields are empty should be skipped."""
        f = tmp_path / "issues.csv"
        f.write_text("title,category\nReal Issue,Auth\n,,\n   ,\n")
        svc = make_service(db_session)
        result = svc.import_file(f, ImportOptions())
        assert result.created_count == 1
        assert result.skipped_count >= 1

    def test_import_skips_row_without_title(self, db_session, tmp_path):
        """Rows with no title value should be skipped with a warning."""
        f = tmp_path / "issues.csv"
        f.write_text("title,category\n,Auth\n")
        svc = make_service(db_session)
        result = svc.import_file(f, ImportOptions())
        assert result.created_count == 0
        assert result.skipped_count == 1
        assert any("title" in w.lower() for w in result.warnings)

    def test_column_mapping_via_options(self, db_session, tmp_path):
        """A user-supplied column_map should override auto-detection."""
        f = tmp_path / "issues.csv"
        f.write_text("Issue Name,Severity\nBug Report,P1\n")
        svc = make_service(db_session)
        opts = ImportOptions(
            filename="issues.csv",
            column_map={"Issue Name": "title", "Severity": "priority"},
        )
        result = svc.import_file(f, opts)
        assert result.created_count == 1

    def test_import_file_not_found_raises(self, db_session, tmp_path):
        """import_file() should raise FileNotFoundError for missing paths."""
        svc = make_service(db_session)
        with pytest.raises(FileNotFoundError):
            svc.import_file(tmp_path / "nonexistent.csv", ImportOptions())

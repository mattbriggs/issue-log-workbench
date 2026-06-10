"""Import service — parse CSV/XLSX spreadsheets and create Issue records."""
from __future__ import annotations

import csv
import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import openpyxl

from issue_workbench.domain.enums import IssueStatus, IssueType, Priority
from issue_workbench.domain.models import Issue, SourceRecord
from issue_workbench.domain.repositories import (
    AbstractIssueRepository,
    AbstractSourceRecordRepository,
)
from issue_workbench.domain.schemas import ImportOptions, ImportResult, RowValidationError

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Canonical field map — maps common spreadsheet header variants to the
# normalised Issue field name.
# ---------------------------------------------------------------------------

CANONICAL_FIELD_MAP: dict[str, str] = {
    "title": "title",
    "name": "title",
    "issue": "title",
    "subject": "title",
    "category": "category",
    "type": "issue_type",
    "issue type": "issue_type",
    "issuetype": "issue_type",
    "status": "status",
    "state": "status",
    "priority": "priority",
    "severity": "priority",
    "description": "description",
    "desc": "description",
    "detail": "description",
    "example": "example",
    "comment": "comment",
    "comments": "comment",
    "notes": "markdown_notes",
    "markdown_notes": "markdown_notes",
    "note": "markdown_notes",
}


# ---------------------------------------------------------------------------
# Parser abstractions (Factory Method pattern)
# ---------------------------------------------------------------------------


class SpreadsheetParser(ABC):
    """Abstract base class for spreadsheet parsers.

    Subclasses must implement parse() to return headers and row dicts.
    """

    @abstractmethod
    def parse(
        self, path: Path, sheet: str | None = None
    ) -> tuple[list[str], list[dict[str, Any]]]:
        """Parse a spreadsheet file and return headers and rows.

        Args:
            path: Filesystem path to the spreadsheet file.
            sheet: Optional worksheet name (XLSX only).

        Returns:
            A tuple of (headers, rows) where rows is a list of dicts keyed by
            the header names.
        """


class CSVParser(SpreadsheetParser):
    """Parser for CSV files using the standard library csv module."""

    def parse(
        self, path: Path, sheet: str | None = None
    ) -> tuple[list[str], list[dict[str, Any]]]:
        """Parse a CSV file into headers and row dicts.

        Args:
            path: Path to the CSV file.
            sheet: Ignored for CSV files.

        Returns:
            Tuple of (headers, rows).

        Raises:
            FileNotFoundError: If the file does not exist.
        """
        logger.debug("Parsing CSV file: %s", path)
        rows: list[dict[str, Any]] = []
        headers: list[str] = []
        # Try utf-8-sig first, fall back to utf-8, then latin-1
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                rows = []
                headers = []
                with path.open(newline="", encoding=encoding) as fh:
                    reader = csv.DictReader(fh)
                    if reader.fieldnames:
                        headers = list(reader.fieldnames)
                    for row in reader:
                        rows.append(dict(row))
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError(f"Cannot decode {path.name}: tried utf-8, latin-1.")
        logger.debug("CSV parsed: %d headers, %d rows", len(headers), len(rows))
        return headers, rows


class XLSXParser(SpreadsheetParser):
    """Parser for XLSX files using openpyxl (no pandas dependency)."""

    def parse(
        self, path: Path, sheet: str | None = None
    ) -> tuple[list[str], list[dict[str, Any]]]:
        """Parse an XLSX file into headers and row dicts.

        Args:
            path: Path to the XLSX file.
            sheet: Worksheet name to read. Defaults to the first sheet.

        Returns:
            Tuple of (headers, rows).

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the requested sheet name does not exist.
        """
        logger.debug("Parsing XLSX file: %s (sheet=%s)", path, sheet)
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        if sheet:
            if sheet not in wb.sheetnames:
                raise ValueError(
                    f"Sheet {sheet!r} not found in {path.name}. "
                    f"Available: {wb.sheetnames}"
                )
            ws = wb[sheet]
        else:
            if len(wb.sheetnames) > 1:
                raise ValueError(
                    f"{path.name} has {len(wb.sheetnames)} worksheets "
                    f"({', '.join(repr(s) for s in wb.sheetnames)}). "
                    f"Specify which sheet to import."
                )
            ws = wb.worksheets[0]

        rows_raw = list(ws.iter_rows(values_only=True))
        wb.close()

        if not rows_raw:
            return [], []

        headers: list[str] = [str(cell) if cell is not None else "" for cell in rows_raw[0]]
        rows: list[dict[str, Any]] = []
        for raw_row in rows_raw[1:]:
            row_dict: dict[str, Any] = {}
            for i, cell in enumerate(raw_row):
                if i < len(headers):
                    row_dict[headers[i]] = str(cell) if cell is not None else ""
            rows.append(row_dict)

        logger.debug("XLSX parsed: %d headers, %d rows", len(headers), len(rows))
        return headers, rows


    @staticmethod
    def list_sheets(path: Path) -> list[str]:
        """Return the worksheet names in an XLSX file without reading row data.

        Args:
            path: Path to the XLSX file.

        Returns:
            Ordered list of worksheet names.
        """
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        names = list(wb.sheetnames)
        wb.close()
        return names


class ParserFactory:
    """Factory that produces the correct SpreadsheetParser for a given file path."""

    @staticmethod
    def create(path: Path) -> SpreadsheetParser:
        """Return the appropriate parser for the given file extension.

        Args:
            path: Path to the file to be parsed.

        Returns:
            A CSVParser for .csv files, XLSXParser for .xlsx/.xls files.

        Raises:
            ValueError: If the file extension is not supported.
        """
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return CSVParser()
        if suffix in {".xlsx", ".xls"}:
            return XLSXParser()
        raise ValueError(
            f"Unsupported file extension {suffix!r}. Supported: .csv, .xlsx, .xls"
        )


# ---------------------------------------------------------------------------
# Import service
# ---------------------------------------------------------------------------


class ImportService:
    """Service that orchestrates importing spreadsheet files into Issue records.

    Attributes:
        issue_repo: Repository for Issue persistence.
        source_repo: Repository for SourceRecord persistence.
    """

    def __init__(
        self,
        issue_repo: AbstractIssueRepository,
        source_repo: AbstractSourceRecordRepository,
    ) -> None:
        """Initialise the import service.

        Args:
            issue_repo: Issue repository implementation.
            source_repo: SourceRecord repository implementation.
        """
        self.issue_repo = issue_repo
        self.source_repo = source_repo

    def import_file(self, path: Path, options: ImportOptions) -> ImportResult:
        """Import a CSV or XLSX file and create Issue records.

        Parses the file, maps columns to normalized fields, creates one Issue
        per row, preserves source metadata, and returns an ImportResult summary.
        Warns if potential duplicates are detected (FR-036).

        Args:
            path: Filesystem path to the CSV or XLSX file.
            options: ImportOptions with optional column_map and sheet_name.

        Returns:
            ImportResult with counts and any validation warnings.

        Raises:
            FileNotFoundError: If the path does not exist.
            ValueError: If the file format is unsupported.
        """
        if not path.exists():
            raise FileNotFoundError(f"Import file not found: {path}")

        logger.info("Starting import of %s", path.name)
        if options.preview:
            logger.info("Preview mode: no records will be committed.")
        parser = ParserFactory.create(path)
        headers, rows = parser.parse(path, sheet=options.sheet_name)

        # Build effective column map
        effective_map = self._build_column_map(headers, options.column_map)
        logger.debug("Effective column map: %s", effective_map)

        # Load existing titles for duplicate detection
        existing_issues = self.issue_repo.list_all()

        result = ImportResult()

        for row_idx, row in enumerate(rows, start=2):  # row 1 = header
            # Skip completely empty rows
            non_empty_values = [v for v in row.values() if v and str(v).strip()]
            if not non_empty_values:
                result.skipped_count += 1
                logger.debug("Skipping empty row %d", row_idx)
                continue

            normalized = self._normalize_row(row, effective_map)

            # Skip rows without a title
            if not normalized.get("title", "").strip():
                result.skipped_count += 1
                result.warnings.append(f"Row {row_idx}: skipped — no title value found.")
                result.row_errors.append(
                    RowValidationError(row=row_idx, field="title", message="No title value found.")
                )
                continue

            title = normalized["title"].strip()

            # Duplicate detection
            if self._detect_duplicates(existing_issues, title):
                result.warnings.append(
                    f"Row {row_idx}: possible duplicate of existing issue with title {title!r}."
                )

            issue = Issue(
                title=title,
                category=normalized.get("category") or None,
                status=self._normalize_status(normalized.get("status", "")).value,
                priority=self._normalize_priority(normalized.get("priority", "")).value,
                issue_type=self._normalize_issue_type(
                    normalized.get("issue_type", "")
                ).value,
                description=normalized.get("description") or None,
                example=normalized.get("example") or None,
                comment=normalized.get("comment") or None,
                markdown_notes=normalized.get("markdown_notes") or None,
                source_file=options.filename or path.name,
                source_sheet=options.sheet_name,
                source_row=row_idx,
            )

            if options.preview:
                result.created_count += 1  # count what would be created
            else:
                saved_issue = self.issue_repo.save(issue)

                # Persist raw source record
                source_record = SourceRecord(
                    issue_id=saved_issue.id,
                    source_file=options.filename or path.name,
                    source_sheet=options.sheet_name,
                    source_row=row_idx,
                    raw_values_json=json.dumps(row, default=str),
                )
                self.source_repo.save(source_record)

                existing_issues.append(saved_issue)
                result.created_count += 1

        result.preview = options.preview
        logger.info(
            "Import complete: %d created, %d skipped, %d warnings (preview=%s)",
            result.created_count,
            result.skipped_count,
            len(result.warnings),
            options.preview,
        )
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_column_map(
        self, headers: list[str], user_map: dict[str, str]
    ) -> dict[str, str]:
        """Build the final header → canonical field mapping.

        First applies automatic detection via CANONICAL_FIELD_MAP, then
        overrides with any user-supplied mappings.

        Args:
            headers: Column headers from the parsed file.
            user_map: User-supplied column_map from ImportOptions.

        Returns:
            Dict mapping source header → canonical field name.
        """
        mapping: dict[str, str] = {}
        for header in headers:
            normalised_header = header.strip().lower()
            if normalised_header in CANONICAL_FIELD_MAP:
                mapping[header] = CANONICAL_FIELD_MAP[normalised_header]
        # User overrides take precedence
        mapping.update(user_map)
        return mapping

    def _normalize_row(
        self, row: dict[str, Any], column_map: dict[str, str]
    ) -> dict[str, Any]:
        """Apply the column map to a raw row dict.

        Args:
            row: Raw row values keyed by header.
            column_map: Header → canonical field name mapping.

        Returns:
            Dict keyed by canonical field names.
        """
        normalized: dict[str, Any] = {}
        for raw_key, value in row.items():
            canonical = column_map.get(raw_key)
            if canonical:
                normalized[canonical] = value
        return normalized

    def _normalize_status(self, raw: str) -> IssueStatus:
        """Convert a raw status string to an IssueStatus enum value.

        Args:
            raw: The raw status string from the spreadsheet.

        Returns:
            The matching IssueStatus, defaulting to IMPORTED if unrecognised.
        """
        if not raw:
            return IssueStatus.IMPORTED
        cleaned = raw.strip().lower().replace(" ", "_").replace("-", "_")
        try:
            return IssueStatus(cleaned)
        except ValueError:
            pass
        # Alias mappings
        aliases: dict[str, IssueStatus] = {
            "open": IssueStatus.IMPORTED,
            "new": IssueStatus.IMPORTED,
            "review": IssueStatus.IN_REVIEW,
            "done": IssueStatus.RESOLVED,
            "complete": IssueStatus.RESOLVED,
            "completed": IssueStatus.RESOLVED,
            "fixed": IssueStatus.RESOLVED,
            "closed": IssueStatus.CLOSED,
            "wontfix": IssueStatus.CLOSED,
        }
        return aliases.get(cleaned, IssueStatus.IMPORTED)

    def _normalize_priority(self, raw: str) -> Priority:
        """Convert a raw priority string to a Priority enum value.

        Args:
            raw: The raw priority string from the spreadsheet.

        Returns:
            The matching Priority, defaulting to UNKNOWN if unrecognised.
        """
        if not raw:
            return Priority.UNKNOWN
        cleaned = raw.strip().lower()
        try:
            return Priority(cleaned)
        except ValueError:
            pass
        aliases: dict[str, Priority] = {
            "p0": Priority.CRITICAL,
            "p1": Priority.HIGH,
            "p2": Priority.MEDIUM,
            "p3": Priority.LOW,
            "blocker": Priority.CRITICAL,
            "urgent": Priority.CRITICAL,
            "major": Priority.HIGH,
            "minor": Priority.LOW,
            "trivial": Priority.LOW,
        }
        return aliases.get(cleaned, Priority.UNKNOWN)

    def _normalize_issue_type(self, raw: str) -> IssueType:
        """Convert a raw type string to an IssueType enum value.

        Args:
            raw: The raw type string from the spreadsheet.

        Returns:
            The matching IssueType, defaulting to OTHER if unrecognised.
        """
        if not raw:
            return IssueType.OTHER
        cleaned = raw.strip().lower()
        try:
            return IssueType(cleaned)
        except ValueError:
            pass
        aliases: dict[str, IssueType] = {
            "defect": IssueType.BUG,
            "error": IssueType.BUG,
            "feature": IssueType.IMPROVEMENT,
            "enhancement": IssueType.IMPROVEMENT,
            "request": IssueType.IMPROVEMENT,
            "story": IssueType.TASK,
        }
        return aliases.get(cleaned, IssueType.OTHER)

    def _detect_duplicates(self, existing_issues: list[Issue], title: str) -> bool:
        """Check whether an issue with the same title already exists.

        Performs a case-insensitive exact match on the title field.

        Args:
            existing_issues: List of already-persisted Issues.
            title: The title to check for duplicates.

        Returns:
            True if a duplicate title is found, False otherwise.
        """
        title_lower = title.strip().lower()
        for existing in existing_issues:
            if existing.title.strip().lower() == title_lower:
                return True
        return False

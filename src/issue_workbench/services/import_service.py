"""Import service — parse CSV/XLSX spreadsheets into the EAV Issue schema."""
from __future__ import annotations

import csv
import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import openpyxl

from issue_workbench.domain.models import Issue, SourceRecord
from issue_workbench.domain.repositories import (
    AbstractColumnRepository,
    AbstractIssueRepository,
    AbstractSourceRecordRepository,
)
from issue_workbench.domain.schemas import ImportOptions, ImportResult

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Spreadsheet parsers (unchanged from original)
# ---------------------------------------------------------------------------


class SpreadsheetParser(ABC):
    @abstractmethod
    def parse(
        self, path: Path, sheet: str | None = None
    ) -> tuple[list[str], list[dict[str, Any]]]:
        """Return (headers, rows) where each row is {header: value}."""


class CSVParser(SpreadsheetParser):
    def parse(
        self, path: Path, sheet: str | None = None
    ) -> tuple[list[str], list[dict[str, Any]]]:
        rows: list[dict[str, Any]] = []
        headers: list[str] = []
        with path.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames:
                headers = list(reader.fieldnames)
            for row in reader:
                rows.append(dict(row))
        return headers, rows


class XLSXParser(SpreadsheetParser):
    def parse(
        self, path: Path, sheet: str | None = None
    ) -> tuple[list[str], list[dict[str, Any]]]:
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

        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if header_row is None:
            return [], []

        headers = [str(h).strip() if h is not None else "" for h in header_row]
        # Drop trailing empty headers
        while headers and not headers[-1]:
            headers.pop()

        rows: list[dict[str, Any]] = []
        for raw_row in rows_iter:
            row = {}
            for i, header in enumerate(headers):
                if header:
                    val = raw_row[i] if i < len(raw_row) else None
                    row[header] = val
            rows.append(row)
        return headers, rows

    @staticmethod
    def list_sheets(path: Path) -> list[str]:
        wb = openpyxl.load_workbook(path, read_only=True)
        names = list(wb.sheetnames)
        wb.close()
        return names


class ParserFactory:
    @staticmethod
    def create(path: Path) -> SpreadsheetParser:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return CSVParser()
        if suffix in (".xlsx", ".xls"):
            return XLSXParser()
        raise ValueError(f"Unsupported file type: {path.suffix}")


# ---------------------------------------------------------------------------
# Import service
# ---------------------------------------------------------------------------


class ImportService:
    """Parse a spreadsheet and persist every row as an Issue with EAV values."""

    def __init__(
        self,
        issue_repo: AbstractIssueRepository,
        col_repo: AbstractColumnRepository,
        source_repo: AbstractSourceRecordRepository,
    ) -> None:
        self.issue_repo = issue_repo
        self.col_repo = col_repo
        self.source_repo = source_repo

    def import_file(self, path: Path, options: ImportOptions) -> ImportResult:
        if not path.exists():
            raise FileNotFoundError(f"Import file not found: {path}")

        logger.info("Starting import of %s (sheet=%s)", path.name, options.sheet_name)
        parser = ParserFactory.create(path)
        headers, rows = parser.parse(path, sheet=options.sheet_name)

        # Apply any user-supplied column renames, then upsert all columns.
        # user column_map: {source_header: new_name} — rename before registering.
        effective_headers = [
            options.column_map.get(h, h) for h in headers if h
        ]

        # Upsert columns into the registry in sheet order.
        col_objects = {}
        for name in effective_headers:
            if name:
                col_objects[name] = self.col_repo.get_or_create(name)

        result = ImportResult()

        for row_idx, raw_row in enumerate(rows, start=2):
            non_empty = [v for v in raw_row.values() if v is not None and str(v).strip()]
            if not non_empty:
                result.skipped_count += 1
                continue

            if options.preview:
                result.created_count += 1
                continue

            issue = Issue(
                source_file=options.filename or path.name,
                source_sheet=options.sheet_name,
                source_row=row_idx,
            )
            self.issue_repo.save(issue)

            for orig_header, value in raw_row.items():
                if not orig_header:
                    continue
                col_name = options.column_map.get(orig_header, orig_header)
                col = col_objects.get(col_name)
                if col is None:
                    continue
                str_val = str(value).strip() if value is not None else ""
                self.issue_repo.set_value(issue, col, str_val)

            # Commit IssueValues for this row
            self.issue_repo.save(issue)

            source_record = SourceRecord(
                issue_id=issue.id,
                source_file=options.filename or path.name,
                source_sheet=options.sheet_name,
                source_row=row_idx,
                raw_values_json=json.dumps(
                    {k: str(v) for k, v in raw_row.items() if k}, default=str
                ),
            )
            self.source_repo.save(source_record)

            result.created_count += 1

        result.preview = options.preview
        logger.info(
            "Import complete: %d created, %d skipped (preview=%s)",
            result.created_count,
            result.skipped_count,
            options.preview,
        )
        return result

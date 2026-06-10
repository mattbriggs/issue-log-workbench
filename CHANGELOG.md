# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Alembic migration story with `workbench db upgrade/downgrade/backup/status` commands
- Import preview mode (`preview=True`) for dry-run validation
- `/health` endpoint with DB liveness check
- Structured JSON log format via `WORKBENCH_LOG_FORMAT=json`
- Parent-existence 404 checks on all nested resource endpoints
- Typed `TransitionRequest` schema replacing raw `dict` body
- `IssueListResponse` wrapper with page/total metadata
- `RowValidationError` per-row import validation reporting
- Attachment validation: zero-byte rejection, size cap, MIME type filter, null-byte filename guard
- Attachment paths stored relative to attachment root; absolute paths no longer exposed in API
- Standardised `{"error": {"code", "message", "details"}}` error payload shape
- GitHub Actions CI: lint, test (3.11+3.12), build, docs, security audit
- `CHANGELOG.md` and release versioning policy
- **Clear All Issues** button on the list page with a browser confirmation prompt; backed by `DELETE /api/issues/` which deletes all issues and redirects via `HX-Redirect`
- `AbstractIssueRepository.delete_all()` and `SQLAlchemyIssueRepository.delete_all()` for bulk deletion
- `IssueService.clear_all_issues()` service method
- `POST /api/imports/sheets` endpoint — accepts an XLSX upload and returns the ordered list of worksheet names without reading row data; used by the import UI for automatic sheet detection
- `XLSXParser.list_sheets(path)` static method for lightweight sheet-name retrieval
- Import UI sheet selector: when an XLSX with multiple worksheets is chosen, the plain text sheet-name field is replaced automatically with a `<select>` dropdown populated from the detected sheet names
- HTMX `responseError` handler on the import form so API-level import errors (e.g. missing sheet) are displayed in the result area instead of silently discarding
- Application logo (24 × 24 px PNG) in the navigation bar, replacing the book emoji

### Changed
- Export dropdown on the list page converted from a non-functional custom `<div>` to a native `<details>/<summary>` element — the dropdown now opens and closes correctly without JavaScript
- `XLSXParser.parse()` now raises a descriptive `ValueError` listing available sheet names when an XLSX file contains multiple worksheets and no `sheet_name` is provided, instead of silently reading whichever sheet `openpyxl` considers "active" (which is not always the first sheet)
- Single-sheet XLSX files now use `wb.worksheets[0]` rather than `wb.active` to ensure the first sheet is always selected regardless of the workbook's last-active state

### Fixed
- `/issues/new` form was sending `IssueType` values for the priorities selector instead of `Priority`
- Buttons in the list-page action bar were misaligned vertically due to Pico CSS default bottom-margin on button elements

## [0.1.0] - 2026-06-09

### Added
- Initial implementation: import, list, detail, dashboard, export, attachments

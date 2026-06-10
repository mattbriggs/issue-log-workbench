# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-06-10

### Added
- **EAV (Entity-Attribute-Value) schema** — column names are registered dynamically from spreadsheet headers at import time; no fixed user-facing columns on the `issues` table
- **`columns` table** — stores each registered column name, inferred type (`text`, `markdown`, `image`), and display order
- **`issue_values` table** — stores each cell as a `(issue_id, column_id, value)` key-value pair with a unique constraint
- **Column type auto-detection** — column type is inferred from the name using word-splitting against pattern sets; columns containing words like `description`, `comment`, or `notes` become `markdown`; columns containing `screenshot`, `image`, or `photo` become `image`
- **`AbstractColumnRepository`** with `get_or_create`, `list_ordered`, and `update_type` methods
- **`SQLAlchemyColumnRepository`** concrete implementation using `db.flush()` for batch-import performance
- **`set_value()`** method on `AbstractIssueRepository` for upsert of individual EAV rows
- **`IssueRead.values`** — `dict[str, str]` field aggregated from `issue_values` via the `Issue.values` property
- **`IssueUpdate`** with `model_config = ConfigDict(extra="allow")` — accepts any registered column name as a field
- Dynamic column headers in the list view — `<th>` elements rendered from the column registry
- Dynamic form fields in the detail view — field type (text input, markdown textarea, image URL input) determined by `col.col_type`
- **`POST /api/imports/sheets`** endpoint — returns worksheet names without reading row data
- Import UI sheet selector — XLSX files with multiple worksheets show an automatic `<select>` dropdown
- **Clear All Issues** button on the list page with browser confirmation prompt; backed by `DELETE /api/issues/`
- Application logo in the navigation bar
- `/health` endpoint with DB liveness check
- Structured JSON error payload: `{"error": {"code", "message", "details"}}`
- HTMX `json-enc` extension on the detail form for JSON-body updates

### Changed
- `Issue` model stripped to system fields only: `id`, `source_file`, `source_sheet`, `source_row`, `created_at`, `updated_at`
- Import service rewritten — all headers upserted into column registry; all cells stored as `IssueValue` rows; no mandatory title column; no canonical field aliases
- Export service rewritten — takes `columns: list[Column]` parameter and builds dynamic headers from the registry
- Dashboard aggregations now look up well-known column names (`Status`, `Category`, `Type`) dynamically instead of reading fixed ORM fields
- List and detail templates rewritten to iterate over `columns` context variable
- `XLSXParser.parse()` raises a descriptive `ValueError` when a multi-sheet workbook is imported without a sheet name
- `column_map` import parameter now renames source headers to arbitrary names (no longer maps to a fixed canonical field set)

### Removed
- Fixed `title`, `category`, `status`, `priority`, `issue_type`, `description`, `example`, `comment`, `markdown_notes`, `resolved_at` columns from `issues` table
- Canonical field map (`CANONICAL_FIELD_MAP`) and enum-based normalisation for status and priority
- `POST /api/issues/{id}/transition` lifecycle transition endpoint
- `IssueStatus`, `IssuePriority`, `IssueType` enums
- CSV column-mapping dropdown UI (`renderMappingRows`, `AUTO_MAP`, `CANONICAL_FIELDS` from `app.js`)

## [0.1.0] - 2026-06-09

### Added
- Initial implementation: import, list, detail, dashboard, export, attachments

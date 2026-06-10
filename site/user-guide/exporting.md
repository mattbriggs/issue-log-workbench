# Exporting Data

Issue Log Workbench can export issue data in three formats.

## Export Formats

### CSV

A plain UTF-8 comma-delimited file with one row per issue. Suitable for importing into Excel, Google Sheets, or further data processing.

**Filename**: `issues_export.csv`

**Columns included**: system fields (`id`, `source_file`, `source_sheet`, `source_row`, `created_at`, `updated_at`) followed by every registered dynamic column in display order.

### XLSX

A formatted Excel workbook. The header row uses bold text and a blue background. Column widths are auto-sized and capped.

**Filename**: `issues_export.xlsx`

**Columns included**: same as CSV — system fields then all registered dynamic columns.

### Markdown

A Markdown document suitable for GitHub, wikis, or review notes. The export contains:

1. A summary table with all issues
2. Per-issue detail sections with all column values, plus decisions and next actions

**Filename**: `issues_export.md`

## Using the Export UI

1. Navigate to the **List** page.
2. Optionally apply filters (search, column filter) to narrow down which issues you want to export.
3. Click the **Export** dropdown button.
4. Select the desired format — **CSV**, **XLSX**, or **Markdown**.
5. Your browser will download the file.

!!! note
    Export respects any active `search`, `filter_col`, and `filter_val` filters passed as
    query parameters. Without filters, all issues are exported.

## Rotating Your Issue Log

A common workflow is to export the current batch, clear the database, and then
import a new spreadsheet. Use the **Clear All Issues** button on the list page
to delete every issue in one step. A confirmation prompt appears before anything
is deleted.

Typical steps:

1. Navigate to the **List** page.
2. Export the current issues as XLSX (or your preferred format) using the **Export** dropdown.
3. Verify the downloaded file contains your expected data.
4. Click **Clear All Issues** and confirm the prompt.
5. Navigate to **Import** and upload the new spreadsheet.

!!! warning
    **Clear All Issues** is irreversible. Always export first if you need to
    keep a copy of the current data.

## Using the API Directly

```bash
# Export all issues as CSV
curl "http://127.0.0.1:8000/api/exports/?format=csv" -o issues_export.csv

# Export all issues as XLSX
curl "http://127.0.0.1:8000/api/exports/?format=xlsx" -o issues_export.xlsx

# Export all issues as Markdown
curl "http://127.0.0.1:8000/api/exports/?format=markdown" -o issues_export.md

# Export issues matching a text search
curl "http://127.0.0.1:8000/api/exports/?format=csv&search=authentication" -o auth_issues.csv

# Export issues where a specific column equals a value
curl "http://127.0.0.1:8000/api/exports/?format=csv&filter_col=Status&filter_val=Blocker" -o blockers.csv
```

## Filter Parameters

| Parameter | Description |
|---|---|
| `format` | `csv`, `xlsx`, or `markdown` (required) |
| `search` | Free-text search across all column values |
| `filter_col` | Column name to filter on (exact match on column name) |
| `filter_val` | Value to match in the specified column |

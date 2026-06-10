# Importing Data

Issue Log Workbench imports spreadsheet rows as issue records.

## File Requirements

| Format | Extension | Notes |
|---|---|---|
| CSV | `.csv` | UTF-8 or UTF-8-BOM encoded; comma-delimited |
| Excel | `.xlsx` | Single-sheet workbooks import automatically; multi-sheet workbooks require selecting a sheet (the UI does this for you) |

The first row must be a header row. Each subsequent row becomes one Issue object. No specific column names are required.

!!! note
    If you have an older binary Excel workbook in `.xls` format, resave it as
    `.xlsx` before importing. The current import path is designed around modern
    Open XML workbooks.

## Dynamic Column Creation

The workbench uses a fully dynamic schema. When you import a spreadsheet:

1. **Each column header becomes a registered Column** in the database. No predefined field names are required.
2. **Each cell value is stored as a key-value pair** linked to its issue and column.
3. **Importing a second worksheet** (from the same or a different workbook) that shares column names will add new rows to the existing columns. Column names that do not exist yet are added to the registry, and previous issues will have blank values for those new columns.

Column names are matched exactly (case-sensitive). Leading and trailing spaces are stripped.

## Column Type Auto-Detection

The importer infers the display type for each column from its name:

| Type | Detected when the column name contains… | Rendered as |
|---|---|---|
| `markdown` | note, notes, description, desc, detail, details, comment, comments, body, content, text, markdown, summary | Multi-line textarea with Markdown preview |
| `image` | screenshot, image, photo, picture, img, thumbnail, graphic, figure, illustration | URL input (image placeholder) |
| `text` | *(all other columns)* | Single-line text input |

Detection uses word-splitting on spaces, underscores, slashes, and hyphens, so a column named `Bug_Description` is detected as `markdown`, and `App Screenshot` is detected as `image`.

You can review and change a column's type after import by editing the column registry directly in the database.

## Using the Import UI

1. Navigate to **Import** in the top navigation bar.
2. Click **Choose file** and select your CSV or XLSX file.
3. **For XLSX files with multiple worksheets**, a **Sheet** dropdown appears automatically — select the sheet you want to import. Single-sheet workbooks skip this step.
4. Optionally provide a **column map** as a JSON object to rename source headers before they are registered. For example, `{"Issue Name":"Title","Sev":"Priority"}` will register columns named `Title` and `Priority` instead of the raw header names.
5. Click **Import**.
6. Review the result summary for created rows, skipped rows, warnings, and any row-level errors.

!!! warning "Multi-sheet XLSX files"
    If you upload an XLSX file with more than one worksheet and no sheet is selected,
    the import is rejected with a list of available sheet names. Select one from the
    dropdown and try again.

## Using the API Directly

```bash
# Import a CSV file
curl -X POST http://127.0.0.1:8000/api/imports/ \
  -F "file=@/path/to/issues.csv"

# Import a specific sheet from a multi-sheet XLSX file
curl -X POST http://127.0.0.1:8000/api/imports/ \
  -F "file=@/path/to/issues.xlsx" \
  -F "sheet_name=Issues"

# List the worksheets in an XLSX file before importing
curl -X POST http://127.0.0.1:8000/api/imports/sheets \
  -F "file=@/path/to/issues.xlsx"
# → {"sheets": ["Summary", "Issues", "Archive"]}

# Rename columns on the way in
curl -X POST http://127.0.0.1:8000/api/imports/ \
  -F "file=@/path/to/issues.csv" \
  -F 'column_map={"Issue Name":"Title","Sev":"Priority"}'
```

The import response includes:

- `created_count`
- `skipped_count`
- `warnings`
- `row_errors`
- `preview`

## Skipped Rows

A row is skipped if all of its cells are empty or contain only whitespace. The import result reports the total skipped count.

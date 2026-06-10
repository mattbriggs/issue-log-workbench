# API Reference

## Overview

Issue Log Workbench exposes a REST API under the `/api/` prefix. The API is consumed by:

- The web UI for import, list, detail, dashboard, and export actions
- Direct `curl` or script-based usage

## Base URL

```
http://127.0.0.1:8000
```

## Authentication

None. The server binds to `127.0.0.1` by default and is not intended to be exposed to a network.

## Content Types

| Direction | Content-Type |
|---|---|
| Request bodies | `application/json` or `multipart/form-data` |
| Responses | `application/json`, `text/csv`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, or `text/markdown` |

## Error Format

All error responses return JSON in the following shape:

```json
{
  "error": {
    "code": "404",
    "message": "Issue 42 not found.",
    "details": null
  }
}
```

HTTP status codes follow standard conventions:

- `200 OK` — success
- `201 Created` — new resource created
- `204 No Content` — successful delete
- `400 Bad Request` — invalid input
- `404 Not Found` — resource does not exist
- `422 Unprocessable Entity` — request validation failure

## Endpoints

### Issues

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/issues/` | List issues with optional filters and pagination |
| `POST` | `/api/issues/` | Create a new issue |
| `DELETE` | `/api/issues/` | Delete **all** issues (clear the database) |
| `GET` | `/api/issues/{id}` | Get a single issue |
| `PUT` | `/api/issues/{id}` | Update an issue (accepts any registered column names as fields) |
| `DELETE` | `/api/issues/{id}` | Delete an issue and all its child records |
| `POST` | `/api/issues/{id}/links` | Add a link to an issue |
| `DELETE` | `/api/issues/{id}/links/{link_id}` | Remove a link |
| `POST` | `/api/issues/{id}/decisions` | Record a decision |
| `DELETE` | `/api/issues/{id}/decisions/{decision_id}` | Remove a decision |
| `POST` | `/api/issues/{id}/actions` | Add a next-action item |
| `PUT` | `/api/issues/{id}/actions/{action_id}` | Update an action item |
| `DELETE` | `/api/issues/{id}/actions/{action_id}` | Remove an action item |

**`PUT /api/issues/{id}` request body**: JSON object with any combination of registered column names as keys. Unknown keys are stored as new column values.

```json
{
  "Status": "Resolved",
  "Comment": "Fixed in build 2.3.1"
}
```

### Imports

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/imports/` | Upload and import a CSV or XLSX file |
| `POST` | `/api/imports/sheets` | List worksheet names in an XLSX file without importing |

**`POST /api/imports/` request**: `multipart/form-data` with fields:

- `file` — upload file (CSV or XLSX)
- `sheet_name` — worksheet name for multi-sheet XLSX files
- `column_map` — optional JSON object mapping source header names to new names, e.g. `{"Old Name":"New Name"}`

**Response**: `ImportResult` — `{ created_count, skipped_count, warnings, row_errors, preview }`

### Dashboard

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/dashboard/` | Get aggregated summary statistics |

**Response**: `DashboardSummary` — `{ total, by_status, by_category, by_type, recently_updated }`

`by_status`, `by_category`, and `by_type` are populated only when columns named `Status`, `Category`, or `Type` (case-insensitive) exist in the column registry.

### Exports

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/exports/` | Export issues as a downloadable file |

**Query parameters**:

| Parameter | Description |
|---|---|
| `format` | `csv`, `xlsx`, or `markdown` (required) |
| `search` | Free-text search across all column values |
| `filter_col` | Column name to filter on |
| `filter_val` | Value to match in the specified column |

### Attachments

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/issues/{issue_id}/attachments/` | List attachments for an issue |
| `POST` | `/api/issues/{issue_id}/attachments/` | Upload a file attachment |
| `DELETE` | `/api/issues/{issue_id}/attachments/{attachment_id}` | Delete an attachment |

## Interactive Docs

FastAPI generates interactive API documentation at:

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

Use those pages as the most exact reference for request and response schemas.

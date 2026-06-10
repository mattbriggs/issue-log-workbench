# Design

## Layered Architecture

The application follows a strict layered architecture to keep concerns separated and to make the business logic independently testable.

```mermaid
flowchart TD
    Web["Web Layer\n(Jinja2 templates + HTMX)"]
    API["API Layer\n(FastAPI routers)"]
    Services["Service Layer\n(Business logic)"]
    Repos["Repository ABCs\n(domain/repositories.py)"]
    Infrastructure["Infrastructure Layer\n(SQLAlchemy repositories)"]
    Domain["Domain Layer\n(models, schemas)"]
    DB[(SQLite)]

    Web --> API
    API --> Services
    Services --> Repos
    Repos --> Infrastructure
    Infrastructure --> DB
    Services --> Domain
    Infrastructure --> Domain
```

### Layers

| Layer | Module(s) | Responsibility |
|---|---|---|
| Domain | `domain/` | ORM models, Pydantic schemas, repository ABCs |
| Infrastructure | `infrastructure/` | Concrete SQLAlchemy repositories, database engine |
| Services | `services/` | All business logic; accepts repository ABCs (testable without DB) |
| API | `api/` | FastAPI routers; parse HTTP requests, call services, return responses |
| Web | `web/` | Jinja2 templates rendered server-side; HTMX for partial updates |

## EAV Data Model

The issue schema is fully dynamic using an Entity-Attribute-Value (EAV) pattern. There are no fixed user-facing columns on the `issues` table. Instead, column names are registered from spreadsheet headers at import time, and each cell value is stored as a key-value pair in `issue_values`.

This allows any spreadsheet to be imported without schema changes, and columns are accumulated across multiple imports — new headers add new column registry entries; existing column names reuse the same registry entry.

```mermaid
erDiagram
    ISSUE {
        int id PK
        string source_file
        string source_sheet
        int source_row
        datetime created_at
        datetime updated_at
    }
    COLUMN {
        int id PK
        string name
        string col_type
        int display_order
    }
    ISSUE_VALUE {
        int id PK
        int issue_id FK
        int column_id FK
        text value
    }
    SOURCE_RECORD {
        int id PK
        int issue_id FK
        string source_file
        string source_sheet
        int source_row
        text raw_values_json
    }
    LINK {
        int id PK
        int issue_id FK
        string url
        string label
        string link_type
    }
    ATTACHMENT {
        int id PK
        int issue_id FK
        string filename
        string storage_path
        string mime_type
        string caption
        datetime created_at
    }
    DECISION {
        int id PK
        int issue_id FK
        text decision
        text rationale
        datetime decided_at
    }
    ACTION_ITEM {
        int id PK
        int issue_id FK
        string title
        string owner
        string status
        date due_date
    }

    ISSUE ||--o{ ISSUE_VALUE : "has"
    COLUMN ||--o{ ISSUE_VALUE : "defines"
    ISSUE ||--o| SOURCE_RECORD : "has"
    ISSUE ||--o{ LINK : "has"
    ISSUE ||--o{ ATTACHMENT : "has"
    ISSUE ||--o{ DECISION : "has"
    ISSUE ||--o{ ACTION_ITEM : "has"
```

### Column Types

Column type is inferred from the column name at registration time using word-splitting against known pattern sets:

| Type | Trigger words | Rendered as |
|---|---|---|
| `markdown` | note, notes, description, comment, body, content, text, … | Multi-line textarea with preview |
| `image` | screenshot, image, photo, picture, img, thumbnail, … | URL input (image placeholder) |
| `text` | *(everything else)* | Single-line text input |

## Repository Pattern

All database access is hidden behind abstract interfaces defined in `domain/repositories.py`. Services depend on the interfaces, not the SQLAlchemy implementations.

```python
class AbstractColumnRepository(AbstractRepository[Column]):
    def get_or_create(self, name: str) -> Column: ...
    def list_ordered(self) -> list[Column]: ...

class AbstractIssueRepository(AbstractRepository[Issue]):
    def list_filtered(self, params: IssueListParams) -> tuple[list[Issue], int]: ...
    def set_value(self, issue: Issue, column: Column, value: str) -> None: ...
    def delete_all(self) -> int: ...
```

Concrete implementations live in `infrastructure/repositories.py` and are injected via FastAPI's dependency-injection system (`api/dependencies.py`).

## Factory Method — Import Parsers

The import service uses the Factory Method pattern to select the correct spreadsheet parser at runtime.

```python
class ParserFactory:
    @staticmethod
    def create(path: Path) -> SpreadsheetParser:
        if path.suffix.lower() == ".csv":
            return CSVParser()
        if path.suffix.lower() in {".xlsx", ".xls"}:
            return XLSXParser()
        raise ValueError(f"Unsupported extension: {path.suffix}")
```

Both `CSVParser` and `XLSXParser` implement `SpreadsheetParser.parse()` returning `(headers, rows)`.

## Strategy Pattern — Export

The export service uses the Strategy pattern so that new export formats can be added without modifying the `ExportService` class.

```python
class ExportService:
    def export(
        self,
        issues: list[Issue],
        columns: list[Column],
        format: str,
    ) -> tuple[bytes, str]: ...
```

The `columns` parameter carries the ordered column registry so that each export strategy can build dynamic headers without querying the database.

## Technology Choices

| Component | Technology | Rationale |
|---|---|---|
| Web framework | FastAPI | Modern, async, great DX, automatic OpenAPI docs |
| ORM | SQLAlchemy 2.0 | Mature, flexible, excellent SQLite support |
| Database | SQLite | Zero-infrastructure, file-based, sufficient for single-user |
| Templates | Jinja2 + HTMX | Server-side rendering with minimal JS; no build step |
| CSS framework | Pico CSS | Classless semantic HTML; minimal customisation needed |
| Config | pydantic-settings | Type-safe, supports .env and env vars |
| Schemas | Pydantic v2 | Fast validation, `extra="allow"` for dynamic fields |
| XLSX | openpyxl | Pure Python, no native dependencies |
| CLI | Click | Ergonomic, well-documented |
| Tests | pytest + httpx | Async-compatible, TestClient for integration tests |

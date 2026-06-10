# Software Requirements Specification

## Issue Workflow Workbench

Version: 0.1  
Status: Draft  
Document Type: IEEE 830-style Software Requirements Specification  
Target System: Local-first issue and requirement log workbench

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) defines the requirements for the **Issue Workflow Workbench**, a lightweight local application for importing spreadsheet-based issue logs and managing each row as an editable issue object.

This document is intended for:

- Product stakeholders defining scope and acceptance criteria
- Designers and developers implementing the system
- Testers validating the system behavior
- Future maintainers extending the system without expanding it into a heavyweight issue platform

### 1.2 Scope

The Issue Workflow Workbench shall provide a reusable local workspace for issue logs, requirements logs, and investigation records that are commonly delivered as CSV or XLSX spreadsheets. The system shall preserve the spreadsheet's overview while adding object-level editing, notes, attachments, references, dashboard summaries, and export capabilities.

The product is explicitly scoped as:

- Local-first
- Single-user
- Lightweight
- Reusable across multiple imported logs
- Focused on investigation and tracking workflows

The product is explicitly not intended to be:

- A multi-user enterprise ticketing platform
- A replacement for Jira, Azure DevOps, or GitHub Issues
- A workflow automation engine
- A cloud-first collaboration system

### 1.3 Definitions, Acronyms, and Abbreviations

| Term | Definition |
|---|---|
| Issue | A normalized record imported from a source spreadsheet row and managed as an editable object |
| Workbench | The local application defined by this SRS |
| Source row | The original spreadsheet row from which an issue was created |
| Attachment | A user-added file associated with an issue |
| Dashboard | A summary view showing issue counts, trends, and grouped slices |
| Markdown notes | Long-form user-authored notes stored per issue using Markdown syntax |
| CSV | Comma-Separated Values |
| XLSX | Microsoft Excel Open XML workbook format |
| CRUD | Create, Read, Update, Delete |
| UI | User Interface |
| API | Application Programming Interface |
| SRS | Software Requirements Specification |

### 1.4 References

| Reference | Description |
|---|---|
| IEEE 830 | IEEE Recommended Practice for Software Requirements Specifications |
| [README.md](/Volumes/Matt_files/Git/mb/issue-log-workbench/README.md) | Project summary |
| [design/2p-0059-issueworkbench.md](/Volumes/Matt_files/Git/mb/issue-log-workbench/design/2p-0059-issueworkbench.md) | Product concept and scope notes |

### 1.5 Overview

Section 2 describes the product context, users, assumptions, and constraints. Section 3 defines the detailed functional and non-functional requirements, interfaces, data requirements, and acceptance-oriented behavior. Section 4 provides supporting models and traceability artifacts.

## 2. Overall Description

### 2.1 Product Perspective

The Issue Workflow Workbench is a standalone local application that sits between spreadsheet-based issue logs and heavyweight issue-management systems. Its primary purpose is to let a user:

1. Import a spreadsheet issue log.
2. Normalize each row into an issue object.
3. Review issues in list and dashboard views.
4. Open a single issue in a focused detail form.
5. Enrich the issue with notes, links, attachments, decisions, and next actions.
6. Export the updated data set to portable output formats.

```mermaid
flowchart LR
    A[CSV/XLSX Issue Log] --> B[Import and Normalization Layer]
    B --> C[(Local SQLite Database)]
    C --> D[List View]
    C --> E[Issue Detail View]
    C --> F[Dashboard View]
    C --> G[Export Layer]
    E --> H[Notes]
    E --> I[Attachments]
    E --> J[Links]
    E --> K[Decisions and Actions]
    G --> L[CSV]
    G --> M[Markdown]
    G --> N[XLSX]
```

### 2.2 Product Functions

At a high level, the system shall:

- Import issue logs from CSV and XLSX
- Preserve source file and row metadata
- Normalize rows into issue objects
- Provide sortable and filterable issue lists
- Provide an issue detail form for editing one record at a time
- Support Markdown notes
- Support attachments and screenshots
- Track links and extracted references
- Track decisions and next actions
- Summarize data through dashboards
- Export issue data and reports

### 2.3 User Classes and Characteristics

| User Class | Description | Technical Profile |
|---|---|---|
| Primary analyst | A consultant, support engineer, product manager, or documentation lead managing a spreadsheet-based issue log | Comfortable with spreadsheets and basic web applications |
| Secondary reviewer | A stakeholder using exported reports rather than the application directly | May not use the application |
| Maintainer | A developer extending the local tool | Familiar with web and SQLite development |

The initial release shall assume a single active user working on a local machine.

### 2.4 Operating Environment

The system shall operate in the following environment:

- Local desktop or laptop computer
- Local web browser for the UI
- Local application server process
- Local SQLite database
- Local filesystem storage for uploaded attachments

### 2.5 Design and Implementation Constraints

The system is constrained by the following product decisions:

- It shall be usable as a local-first application without network dependency for core workflows.
- It shall support a single-user model in the initial release.
- It shall use a file-based relational database or an equivalent local embedded datastore.
- It shall support spreadsheet import and portable export.
- It shall remain intentionally small in scope.

### 2.6 User Documentation

The delivered system should include:

- A quick-start guide for launching the application
- Import instructions for CSV/XLSX files
- A field-mapping guide if import mapping is configurable
- An export guide describing output formats

### 2.7 Assumptions and Dependencies

- Users will have issue logs in CSV or XLSX format.
- Users will run the application on a machine with read/write access to local files.
- Users will use a modern desktop browser.
- Imported spreadsheets may contain inconsistent column names and mixed issue types.
- Attachments will be stored locally and are not required to sync to a remote system.

## 3. Specific Requirements

### 3.1 External Interface Requirements

#### 3.1.1 User Interfaces

The system shall provide the following primary user interface areas:

- Import screen
- Issue list view
- Issue detail view
- Dashboard view
- Export controls

##### 3.1.1.1 UI Wireframe: Issue List and Detail

```mermaid
block-beta
columns 12
  AppTitle["Issue Workflow Workbench"]:12
  ImportBtn["Import"]:2 FilterBar["Filters / Search"]:6 SortCtl["Sort"]:2 ExportBtn["Export"]:2
  ListTitle["Issue List"]:5 DetailTitle["Issue Detail"]:7
  Table["ID | Title | Category | Status | Priority | Updated"]:5 Summary["Summary / Classification"]:7
  Pager["Pagination / Infinite Scroll"]:5 Evidence["Examples / Comments / Links"]:7
  SpaceA:5 Notes["Markdown Notes"]:7
  SpaceB:5 Actions["Decisions / Next Actions"]:7
  SpaceC:5 Files["Attachments"]:7
  SpaceD:5 SaveBar["Save / Revert"]:7
```

##### 3.1.1.2 UI Wireframe: Dashboard

```mermaid
block-beta
columns 12
  DashTitle["Dashboard"]:12
  Total["Total Issues"]:3 Open["Open"]:3 Blockers["Blockers"]:3 Questions["Open Questions"]:3
  Status["By Status"]:3 Category["By Category"]:3 Type["By Type"]:3 Recent["Recently Updated"]:3
```

#### 3.1.2 Hardware Interfaces

No specialized hardware interfaces are required. The system shall support standard keyboard, mouse, and trackpad interaction. If drag-and-drop attachment upload is implemented, it shall use standard desktop file drag-and-drop behavior.

#### 3.1.3 Software Interfaces

The system shall interface with:

- Local filesystem for import and attachment storage
- CSV files
- XLSX files
- Local embedded database
- Local browser through HTTP on a loopback interface or equivalent local application runtime

#### 3.1.4 Communications Interfaces

The system does not require internet connectivity for core workflows. If the application exposes a local HTTP interface, it shall be limited to local machine access by default.

### 3.2 Functional Requirements

#### 3.2.1 Use Case Model

```mermaid
flowchart LR
    U[Primary Analyst]
    U --> UC1[Import Spreadsheet]
    U --> UC2[Review Issue List]
    U --> UC3[Filter and Sort Issues]
    U --> UC4[Open Issue Detail]
    U --> UC5[Edit Issue Fields]
    U --> UC6[Write Markdown Notes]
    U --> UC7[Attach Files]
    U --> UC8[Manage Links]
    U --> UC9[Record Decisions and Actions]
    U --> UC10[View Dashboard]
    U --> UC11[Export Data]
```

#### 3.2.2 Functional Requirement List

| ID | Requirement |
|---|---|
| FR-001 | The system shall import issue logs from CSV files. |
| FR-002 | The system shall import issue logs from XLSX files. |
| FR-003 | The system shall allow a user to map source columns to system fields when source columns do not exactly match expected names. |
| FR-004 | The system shall preserve the original source filename, worksheet name if applicable, and row identifier for each imported issue. |
| FR-005 | The system shall preserve unmapped or unnormalized source data in a retrievable form per issue. |
| FR-006 | The system shall create one issue object per imported row. |
| FR-007 | The system shall assign each issue a unique local identifier. |
| FR-008 | The system shall provide a list view of all imported issues. |
| FR-009 | The system shall allow sorting of issues by at least ID, status, category, priority, and last updated date. |
| FR-010 | The system shall allow filtering of issues by at least status, category, priority, issue type, and text search. |
| FR-011 | The system shall allow a user to open one issue from the list view into a detail view. |
| FR-012 | The system shall allow editing of issue summary fields including title, category, status, priority, and issue type. |
| FR-013 | The system shall allow editing of imported text fields such as example, comment, and description. |
| FR-014 | The system shall support Markdown notes for each issue. |
| FR-015 | The system shall render a readable preview of Markdown notes. |
| FR-016 | The system shall allow attaching one or more files to an issue. |
| FR-017 | The system shall store attachment metadata including filename, storage path, media type, and created date. |
| FR-018 | The system shall allow removal of an attachment reference from an issue. |
| FR-019 | The system shall extract URLs from imported text fields when such URLs are present. |
| FR-020 | The system shall allow a user to add, edit, and remove issue links manually. |
| FR-021 | The system shall allow a user to record one or more decisions for an issue. |
| FR-022 | The system shall allow a user to record one or more next actions for an issue. |
| FR-023 | The system shall allow each next action to include status, owner, and optional due date. |
| FR-024 | The system shall display summary counts by status. |
| FR-025 | The system shall display summary counts by category. |
| FR-026 | The system shall display summary counts by issue type. |
| FR-027 | The system shall display a dashboard view of open questions and blockers when such classifications exist in the data. |
| FR-028 | The system shall update issue timestamps when issue data changes. |
| FR-029 | The system shall allow exporting issue data to CSV. |
| FR-030 | The system shall allow exporting issue data to Markdown report format. |
| FR-031 | The system shall allow exporting issue data to XLSX. |
| FR-032 | The system shall preserve edits across application restarts. |
| FR-033 | The system shall support creation of a new empty issue after initial import. |
| FR-034 | The system shall support marking an issue as resolved or closed. |
| FR-035 | The system shall store the resolution date when an issue is marked resolved. |
| FR-036 | The system shall warn the user when an import operation may create duplicate issues within the current workspace. |

#### 3.2.3 Import Workflow

```mermaid
sequenceDiagram
    actor User
    participant UI as Import UI
    participant Importer as Import Service
    participant DB as SQLite

    User->>UI: Select CSV/XLSX file
    UI->>Importer: Submit file and import options
    Importer->>Importer: Parse columns and rows
    Importer->>Importer: Map fields and normalize values
    Importer->>DB: Insert source metadata and issues
    DB-->>Importer: Persisted records
    Importer-->>UI: Import summary and validation warnings
    UI-->>User: Show created issues and exceptions
```

#### 3.2.4 Issue Editing Workflow

```mermaid
sequenceDiagram
    actor User
    participant List as List View
    participant Detail as Issue Detail View
    participant Service as Issue Service
    participant DB as SQLite

    User->>List: Open issue
    List->>Service: Request issue detail
    Service->>DB: Load issue and related objects
    DB-->>Service: Issue, links, attachments, actions, decisions
    Service-->>Detail: Populate form
    User->>Detail: Edit fields and notes
    Detail->>Service: Save issue changes
    Service->>DB: Update issue and timestamp
    DB-->>Service: Save complete
    Service-->>Detail: Updated issue returned
```

#### 3.2.5 Issue Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Imported
    Imported --> Triaged
    Triaged --> InReview
    InReview --> Blocked
    InReview --> Resolved
    Blocked --> InReview
    Resolved --> Closed
    Closed --> Reopened
    Reopened --> InReview
```

#### 3.2.6 Detailed Behavioral Requirements

##### 3.2.6.1 Import Requirements

- FR-001 through FR-007 shall apply during the import process.
- The system shall validate that the selected file is readable before import begins.
- The system shall present a summary of imported rows, skipped rows, and validation issues after import.
- The system should tolerate missing optional columns.
- The system should normalize common variants for status and priority values when mappings are configured.

##### 3.2.6.2 List View Requirements

- The list view shall support fast scanning across all issues.
- The list view shall indicate whether an issue has notes, attachments, links, or open actions.
- The list view shall allow navigation from a selected row to the issue detail view.
- The list view should preserve the user’s active filters and sort order during the current session.

##### 3.2.6.3 Issue Detail Requirements

- The issue detail view shall present issue information in logical sections.
- The issue detail view shall support direct editing of fields without requiring spreadsheet manipulation.
- The issue detail view shall show source metadata and original imported values.
- The issue detail view should distinguish editable normalized fields from preserved raw source data.

##### 3.2.6.4 Notes, Links, Decisions, and Actions

- Markdown notes shall be editable as long-form text.
- Links shall be represented as separate records associated with an issue.
- Decisions shall preserve decision text, rationale, and decision date.
- Next actions shall preserve title, owner, status, and optional due date.

##### 3.2.6.5 Dashboard Requirements

- The dashboard shall provide summary slices that support triage and review.
- The dashboard should allow drill-down from a summary tile or grouped count into the corresponding filtered issue list.
- The dashboard should show recently updated issues.

##### 3.2.6.6 Export Requirements

- Export shall include normalized issue fields.
- Export should include related notes, links, and actions when the target format can reasonably represent them.
- Export to Markdown shall provide a human-readable report format suitable for review or sharing.

### 3.3 Data Requirements

#### 3.3.1 Conceptual Domain Model

```mermaid
classDiagram
    class Issue {
        +int id
        +string title
        +string category
        +string status
        +string priority
        +string issueType
        +text description
        +text example
        +text comment
        +text markdownNotes
        +string sourceFile
        +string sourceSheet
        +int sourceRow
        +datetime createdAt
        +datetime updatedAt
        +datetime resolvedAt
    }

    class Link {
        +int id
        +string url
        +string label
        +string linkType
    }

    class Attachment {
        +int id
        +string filename
        +string storagePath
        +string mimeType
        +string caption
        +datetime createdAt
    }

    class Decision {
        +int id
        +text decision
        +text rationale
        +datetime decidedAt
    }

    class ActionItem {
        +int id
        +string title
        +string owner
        +string status
        +date dueDate
    }

    class SourceRecord {
        +int id
        +string sourceFile
        +string sourceSheet
        +int sourceRow
        +json rawValues
    }

    Issue "1" --> "0..*" Link : has
    Issue "1" --> "0..*" Attachment : has
    Issue "1" --> "0..*" Decision : records
    Issue "1" --> "0..*" ActionItem : drives
    Issue "1" --> "1" SourceRecord : preserves
```

#### 3.3.2 Logical Data Model

```mermaid
erDiagram
    ISSUE {
        integer id PK
        string title
        string category
        string status
        string priority
        string issue_type
        text description
        text example
        text comment
        text markdown_notes
        datetime created_at
        datetime updated_at
        datetime resolved_at
    }

    SOURCE_RECORD {
        integer id PK
        integer issue_id FK
        string source_file
        string source_sheet
        integer source_row
        text raw_values_json
    }

    LINK {
        integer id PK
        integer issue_id FK
        string url
        string label
        string link_type
    }

    ATTACHMENT {
        integer id PK
        integer issue_id FK
        string filename
        string storage_path
        string mime_type
        string caption
        datetime created_at
    }

    DECISION {
        integer id PK
        integer issue_id FK
        text decision
        text rationale
        datetime decided_at
    }

    ACTION_ITEM {
        integer id PK
        integer issue_id FK
        string title
        string owner
        string status
        date due_date
    }

    ISSUE ||--|| SOURCE_RECORD : preserves
    ISSUE ||--o{ LINK : has
    ISSUE ||--o{ ATTACHMENT : has
    ISSUE ||--o{ DECISION : records
    ISSUE ||--o{ ACTION_ITEM : drives
```

#### 3.3.3 Data Integrity Requirements

- Each issue shall have a unique local identifier.
- Each related record shall reference a valid issue.
- Deleting an issue shall either delete dependent child records or prevent deletion until the user confirms the effect.
- Attachment metadata shall remain synchronized with stored file references.
- Source metadata shall remain retrievable after field normalization and editing.

### 3.4 Performance Requirements

| ID | Requirement |
|---|---|
| PR-001 | The system should import a spreadsheet containing up to 5,000 rows without unacceptable degradation on a typical modern laptop. |
| PR-002 | The system should display the initial issue list for a dataset of 5,000 issues within 3 seconds under normal local conditions. |
| PR-003 | The system should save ordinary issue edits within 1 second under normal local conditions. |
| PR-004 | The system should render dashboard summary counts within 2 seconds for the supported local dataset size. |

### 3.5 Design Constraints

| ID | Constraint |
|---|---|
| DC-001 | The initial release shall operate as a local single-user application. |
| DC-002 | The initial release shall not require cloud infrastructure for core workflows. |
| DC-003 | The persisted data store shall support relational queries across issues and related records. |
| DC-004 | The application shall preserve portable import and export workflows centered on spreadsheets and Markdown. |

### 3.6 Software System Attributes

#### 3.6.1 Reliability

- The system shall persist successfully saved edits across restarts.
- The system should recover gracefully from invalid import rows without aborting the entire import whenever practical.
- The system should log import and persistence errors in a form usable for diagnosis.

#### 3.6.2 Availability

- The system is intended for local interactive use and does not require 24x7 uptime.
- The system shall be launchable on demand by the user.

#### 3.6.3 Security

| ID | Requirement |
|---|---|
| SR-001 | The system shall restrict the default application interface to local-machine access. |
| SR-002 | The system shall store attachments only in user-accessible local storage locations configured for the application. |
| SR-003 | The system should sanitize uploaded filenames or generated storage paths to reduce path-handling risks. |
| SR-004 | The system should validate imported files before processing. |

#### 3.6.4 Maintainability

- The domain model shall separate issues from related entities such as links, attachments, decisions, and actions.
- The import layer should be isolated from the UI layer.
- The export layer should be isolated from the UI layer.
- Requirements shall remain traceable through stable IDs in this document.

#### 3.6.5 Portability

- The system should be runnable on common desktop operating systems supported by the chosen implementation stack.
- The persisted project data should remain portable by virtue of SQLite and filesystem-based attachments or an equivalent local representation.

#### 3.6.6 Usability

| ID | Requirement |
|---|---|
| UR-001 | The UI shall preserve the spreadsheet advantage of fast scanning across many issues. |
| UR-002 | The UI shall provide a focused form view for understanding one issue in depth. |
| UR-003 | The UI should minimize configuration steps required before the first useful import. |
| UR-004 | The UI should distinguish clearly between summary, evidence, notes, decisions, actions, and resolution data. |

### 3.7 Business Rules

| ID | Rule |
|---|---|
| BR-001 | The product shall remain intentionally small and shall not require enterprise workflow configuration to be useful. |
| BR-002 | A spreadsheet row is the initial source artifact, but the issue object is the primary working artifact after import. |
| BR-003 | Preserving source provenance is required so users can verify how imported data was normalized. |
| BR-004 | The system shall prioritize investigation support over formal ticket routing. |

### 3.8 Acceptance Criteria Summary

The minimum viable release shall be considered acceptable if it supports the following end-to-end scenario:

1. A user imports a CSV or XLSX issue log.
2. The system creates issue records with preserved source metadata.
3. The user can view all issues in a sortable and filterable list.
4. The user can open one issue and edit status, category, notes, comments, and next actions.
5. The user can attach at least one file to an issue.
6. The user can review counts by status and category in a dashboard.
7. The user can export the updated data to CSV or Markdown.

## 4. Supporting Models and Analysis

### 4.1 Activity Model

```mermaid
flowchart TD
    A[Start] --> B[Import Spreadsheet]
    B --> C[Normalize Rows]
    C --> D[Create Issue Objects]
    D --> E[Review Issue List]
    E --> F[Open Issue Detail]
    F --> G[Add Notes and Evidence]
    G --> H[Record Decisions and Actions]
    H --> I[Review Dashboard]
    I --> J[Export Results]
    J --> K[End]
```

### 4.2 Component Model

```mermaid
flowchart LR
    UI[Web UI]
    IMPORT[Import Service]
    ISSUE[Issue Service]
    DASH[Dashboard Service]
    EXPORT[Export Service]
    FILES[Attachment Storage]
    DB[(SQLite Database)]

    UI --> IMPORT
    UI --> ISSUE
    UI --> DASH
    UI --> EXPORT
    IMPORT --> DB
    ISSUE --> DB
    DASH --> DB
    EXPORT --> DB
    ISSUE --> FILES
```

### 4.3 Deployment Model

```mermaid
flowchart TD
    subgraph UserMachine[User Workstation]
        Browser[Local Browser]
        App[Local Application Process]
        DB[(SQLite File)]
        Store[Attachment Directory]
        Source[Imported CSV/XLSX Files]
    end

    Browser --> App
    App --> DB
    App --> Store
    App --> Source
```

### 4.4 Traceability Matrix

| Use Case | Related Functional Requirements |
|---|---|
| Import Spreadsheet | FR-001 to FR-007, FR-036 |
| Review Issue List | FR-008 to FR-010 |
| Open Issue Detail | FR-011 |
| Edit Issue Fields | FR-012, FR-013, FR-028, FR-032, FR-034, FR-035 |
| Write Markdown Notes | FR-014, FR-015 |
| Attach Files | FR-016 to FR-018 |
| Manage Links | FR-019, FR-020 |
| Record Decisions and Actions | FR-021 to FR-023 |
| View Dashboard | FR-024 to FR-027 |
| Export Data | FR-029 to FR-031 |

## Appendix A. Recommended Initial Field Set

The initial normalized issue schema should support at least the following user-facing fields:

- Title
- Category
- Status
- Priority
- Issue type
- Description
- Example
- Comment
- Markdown notes
- Decision summary
- Next action summary
- Owner
- Resolution status
- Created at
- Updated at
- Resolved at
- Source filename
- Source worksheet
- Source row number

## Appendix B. Out of Scope for Initial Release

The following features are intentionally out of scope unless explicitly added by a later revision:

- Multi-user collaboration
- Authentication and role-based authorization
- Cloud synchronization
- Workflow automation rules
- Email notifications
- Third-party issue tracker synchronization
- Custom reporting engines beyond bounded export formats
- Full enterprise process configuration

## Appendix C. Revision Notes

This draft SRS is derived from the current project brief and design concept documents in this repository. It is intended to establish an implementation-ready baseline while preserving the product's central constraint: a lightweight local issue-object workbench rather than a generalized ticketing platform.

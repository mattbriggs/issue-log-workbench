# Issue Log Workbench

**Issue Log Workbench** is a local-first, single-user web application for managing issue logs. Import your spreadsheet data, normalise each row into a structured Issue object, and work through your issues with list/dashboard views, a detailed edit form, and flexible export options.

## Key Features

| Feature | Description |
|---|---|
| Import | Load CSV or XLSX files; multi-sheet workbooks show an automatic sheet selector; auto-detect or manually map columns |
| List view | Sortable, filterable table with badge indicators for notes, attachments, and actions |
| Detail form | Edit all fields, add Markdown notes, manage links, decisions, next actions, and file attachments |
| Dashboard | Summary statistics by status, category, and type; recently updated issues feed |
| Export | Download as CSV, XLSX, or Markdown report via a native dropdown on the list page |
| Clear All | Delete the entire issue set in one step (with confirmation) — useful when rotating to a new batch |
| Lifecycle | Enforce valid status transitions: Imported → Triaged → In Review → Resolved → Closed |

## Quick Navigation

- **[Quick Start](user-guide/quickstart.md)** — get the app running in under 5 minutes
- **[Importing Data](user-guide/importing.md)** — how to import a spreadsheet
- **[Exporting Data](user-guide/exporting.md)** — export formats and options
- **[Launching as a macOS App](user-guide/macos-automator.md)** — wrap the local server in an Automator app
- **[Design](design.md)** — architecture and design decisions
- **[API Reference](api/overview.md)** — REST API endpoint reference

## Design Philosophy

- **Local-first**: all data lives in a SQLite database on your own machine; no cloud account needed
- **Single-user**: designed for one analyst working through a batch of issues
- **Minimal dependencies**: runs with a simple `pip install` and a single CLI command
- **Hackable**: clean layered architecture (Domain → Services → API → Web) makes it easy to extend

## Documentation Layout

This repository uses the following MkDocs layout:

- `site/` contains the Markdown source content
- `docs/` contains the generated static site for GitHub Pages

Run `mkdocs build --clean` whenever you want to refresh the published output.

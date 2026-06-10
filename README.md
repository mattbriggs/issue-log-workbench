# Issue Log Workbench

![Version](https://img.shields.io/badge/version-0.2.0-informational)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Docs](https://img.shields.io/badge/docs-MkDocs%20Material-526CFE)

Issue Log Workbench is a local-first, single-user web application for turning spreadsheet issue logs into structured issue objects backed by SQLite. It is designed for recurring review, triage, and investigation workflows where a flat spreadsheet stops being a good working surface.

![Issue Log Workbench](design/issue-log-workbench-200.png)

## What It Does

- Import issue data from CSV and XLSX spreadsheets — any column layout, no predefined fields
- Register columns dynamically from spreadsheet headers; re-import adds new columns without losing existing data
- Review work in list, detail, and dashboard views
- Column types (plain text, Markdown preview, image) are auto-detected from header names
- Add links, decisions, actions, and file attachments to any issue
- Export the working set as CSV, XLSX, or Markdown
- Run entirely on your own machine with a local SQLite database

## Quick Start

```bash
git clone https://github.com/mattbriggs/issue-log-workbench.git
cd issue-log-workbench

python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

workbench init-db
workbench serve
```

Open `http://127.0.0.1:8000`.

## Configuration

Settings are loaded from environment variables prefixed with `WORKBENCH_` or from a local `.env` file.

| Variable | Default | Description |
|---|---|---|
| `WORKBENCH_HOST` | `127.0.0.1` | Bind address for the local server |
| `WORKBENCH_PORT` | `8000` | Local server port |
| `WORKBENCH_DEBUG` | `false` | Enable debug logging and reload-oriented behavior |
| `WORKBENCH_DATA_DIR` | `~/.issue_workbench` | Root directory for the SQLite database and attachments |
| `WORKBENCH_MAX_ATTACHMENT_BYTES` | `52428800` | Maximum attachment size in bytes |
| `WORKBENCH_LOG_FORMAT` | `text` | Log format: `text` or `json` |

## CLI Commands

```bash
workbench serve
workbench init-db
workbench db upgrade
workbench db backup
workbench db status
```

## Documentation

The project documentation is built with MkDocs.

- Documentation source lives in `site/`
- Built static output is generated into `docs/`

Useful commands:

```bash
mkdocs serve
mkdocs build --clean
```

This layout is intended for GitHub Pages publishing from the repository `docs/` folder.

## GitHub Pages

To publish the documentation from the current branch:

1. Edit the docs source in `site/`.
2. Run `mkdocs build --clean`.
3. Commit the generated `docs/` output.
4. In GitHub repository settings, configure Pages to serve from the branch `docs/` folder.

## User Guides

- `site/user-guide/quickstart.md`
- `site/user-guide/importing.md`
- `site/user-guide/exporting.md`
- `site/user-guide/macos-automator.md`

## Project Layout

```text
issue-log-workbench/
├── src/                     # Application package
├── tests/                   # Unit and integration tests
├── site/                    # MkDocs source content
├── docs/                    # Generated MkDocs site for GitHub Pages
├── design/                  # Design and specification documents
├── pyproject.toml
└── mkdocs.yml
```

## License

MIT

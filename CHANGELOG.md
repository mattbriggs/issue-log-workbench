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

### Fixed
- `/issues/new` form was sending `IssueType` values for the priorities selector instead of `Priority`

## [0.1.0] - 2026-06-09

### Added
- Initial implementation: import, list, detail, dashboard, export, attachments

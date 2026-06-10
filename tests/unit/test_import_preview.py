"""Unit tests for import preview mode."""
from __future__ import annotations
import pytest
from issue_workbench.domain.schemas import ImportOptions
from issue_workbench.infrastructure.repositories import (
    SQLAlchemyIssueRepository,
    SQLAlchemySourceRecordRepository,
)
from issue_workbench.services.import_service import ImportService


def _make_svc(db_session):
    return ImportService(
        issue_repo=SQLAlchemyIssueRepository(db_session),
        source_repo=SQLAlchemySourceRecordRepository(db_session),
    )


class TestImportPreviewMode:
    def test_preview_returns_counts_but_creates_no_records(self, db_session, sample_csv_path):
        svc = _make_svc(db_session)
        result = svc.import_file(sample_csv_path, ImportOptions(preview=True))
        assert result.preview is True
        assert result.created_count == 2
        # No issues should be in the DB
        from issue_workbench.domain.schemas import IssueListParams
        issues, total = SQLAlchemyIssueRepository(db_session).list_filtered(IssueListParams())
        assert total == 0

    def test_non_preview_creates_records(self, db_session, sample_csv_path):
        svc = _make_svc(db_session)
        result = svc.import_file(sample_csv_path, ImportOptions(preview=False))
        assert result.preview is False
        assert result.created_count == 2
        from issue_workbench.domain.schemas import IssueListParams
        _, total = SQLAlchemyIssueRepository(db_session).list_filtered(IssueListParams())
        assert total == 2

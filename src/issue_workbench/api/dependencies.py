"""FastAPI dependency injection providers."""
from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from fastapi import Depends
from sqlalchemy.orm import Session

from issue_workbench.config import Settings, settings
from issue_workbench.infrastructure.database import get_db
from issue_workbench.infrastructure.repositories import (
    SQLAlchemyActionItemRepository,
    SQLAlchemyAttachmentRepository,
    SQLAlchemyColumnRepository,
    SQLAlchemyDecisionRepository,
    SQLAlchemyIssueRepository,
    SQLAlchemyLinkRepository,
    SQLAlchemySourceRecordRepository,
)
from issue_workbench.services.attachment_service import AttachmentService
from issue_workbench.services.dashboard_service import DashboardService
from issue_workbench.services.export_service import ExportService
from issue_workbench.services.import_service import ImportService
from issue_workbench.services.issue_service import IssueService


def get_settings() -> Settings:
    return settings


def get_db_session() -> Generator[Session, None, None]:
    yield from get_db()


def get_col_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyColumnRepository:
    return SQLAlchemyColumnRepository(db)


def get_issue_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyIssueRepository:
    return SQLAlchemyIssueRepository(db)


def get_link_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyLinkRepository:
    return SQLAlchemyLinkRepository(db)


def get_decision_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyDecisionRepository:
    return SQLAlchemyDecisionRepository(db)


def get_action_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyActionItemRepository:
    return SQLAlchemyActionItemRepository(db)


def get_source_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemySourceRecordRepository:
    return SQLAlchemySourceRecordRepository(db)


def get_attachment_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyAttachmentRepository:
    return SQLAlchemyAttachmentRepository(db)


def get_issue_service(
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    col_repo: SQLAlchemyColumnRepository = Depends(get_col_repo),
    link_repo: SQLAlchemyLinkRepository = Depends(get_link_repo),
    decision_repo: SQLAlchemyDecisionRepository = Depends(get_decision_repo),
    action_repo: SQLAlchemyActionItemRepository = Depends(get_action_repo),
) -> IssueService:
    return IssueService(
        issue_repo=issue_repo,
        col_repo=col_repo,
        link_repo=link_repo,
        decision_repo=decision_repo,
        action_repo=action_repo,
    )


def get_import_service(
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    col_repo: SQLAlchemyColumnRepository = Depends(get_col_repo),
    source_repo: SQLAlchemySourceRecordRepository = Depends(get_source_repo),
) -> ImportService:
    return ImportService(
        issue_repo=issue_repo,
        col_repo=col_repo,
        source_repo=source_repo,
    )


def get_dashboard_service(
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    col_repo: SQLAlchemyColumnRepository = Depends(get_col_repo),
) -> DashboardService:
    return DashboardService(issue_repo=issue_repo, col_repo=col_repo)


def get_export_service() -> ExportService:
    return ExportService()


def get_attachment_service(
    attachment_repo: SQLAlchemyAttachmentRepository = Depends(get_attachment_repo),
    app_settings: Settings = Depends(get_settings),
) -> AttachmentService:
    return AttachmentService(
        repo=attachment_repo,
        attachments_dir=app_settings.attachments_dir,
    )

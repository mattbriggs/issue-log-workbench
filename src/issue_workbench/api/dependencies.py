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
    """Return the application settings singleton.

    Returns:
        The global Settings instance.
    """
    return settings


def get_db_session() -> Generator[Session, None, None]:
    """Yield an active database session.

    Yields:
        A SQLAlchemy Session, closed after the request completes.
    """
    yield from get_db()


def get_issue_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyIssueRepository:
    """Provide a SQLAlchemyIssueRepository bound to the current session.

    Args:
        db: Injected database session.

    Returns:
        A SQLAlchemyIssueRepository instance.
    """
    return SQLAlchemyIssueRepository(db)


def get_link_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyLinkRepository:
    """Provide a SQLAlchemyLinkRepository.

    Args:
        db: Injected database session.

    Returns:
        A SQLAlchemyLinkRepository instance.
    """
    return SQLAlchemyLinkRepository(db)


def get_decision_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyDecisionRepository:
    """Provide a SQLAlchemyDecisionRepository.

    Args:
        db: Injected database session.

    Returns:
        A SQLAlchemyDecisionRepository instance.
    """
    return SQLAlchemyDecisionRepository(db)


def get_action_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyActionItemRepository:
    """Provide a SQLAlchemyActionItemRepository.

    Args:
        db: Injected database session.

    Returns:
        A SQLAlchemyActionItemRepository instance.
    """
    return SQLAlchemyActionItemRepository(db)


def get_source_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemySourceRecordRepository:
    """Provide a SQLAlchemySourceRecordRepository.

    Args:
        db: Injected database session.

    Returns:
        A SQLAlchemySourceRecordRepository instance.
    """
    return SQLAlchemySourceRecordRepository(db)


def get_attachment_repo(
    db: Session = Depends(get_db_session),
) -> SQLAlchemyAttachmentRepository:
    """Provide a SQLAlchemyAttachmentRepository.

    Args:
        db: Injected database session.

    Returns:
        A SQLAlchemyAttachmentRepository instance.
    """
    return SQLAlchemyAttachmentRepository(db)


def get_issue_service(
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    link_repo: SQLAlchemyLinkRepository = Depends(get_link_repo),
    decision_repo: SQLAlchemyDecisionRepository = Depends(get_decision_repo),
    action_repo: SQLAlchemyActionItemRepository = Depends(get_action_repo),
) -> IssueService:
    """Provide an IssueService with all required repositories.

    Args:
        issue_repo: Issue repository.
        link_repo: Link repository.
        decision_repo: Decision repository.
        action_repo: ActionItem repository.

    Returns:
        A configured IssueService instance.
    """
    return IssueService(
        issue_repo=issue_repo,
        link_repo=link_repo,
        decision_repo=decision_repo,
        action_repo=action_repo,
    )


def get_import_service(
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    source_repo: SQLAlchemySourceRecordRepository = Depends(get_source_repo),
) -> ImportService:
    """Provide an ImportService.

    Args:
        issue_repo: Issue repository.
        source_repo: SourceRecord repository.

    Returns:
        A configured ImportService instance.
    """
    return ImportService(issue_repo=issue_repo, source_repo=source_repo)


def get_dashboard_service(
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
) -> DashboardService:
    """Provide a DashboardService.

    Args:
        issue_repo: Issue repository.

    Returns:
        A configured DashboardService instance.
    """
    return DashboardService(issue_repo=issue_repo)


def get_export_service() -> ExportService:
    """Provide an ExportService.

    Returns:
        A configured ExportService instance.
    """
    return ExportService()


def get_attachment_service(
    attachment_repo: SQLAlchemyAttachmentRepository = Depends(get_attachment_repo),
    app_settings: Settings = Depends(get_settings),
) -> AttachmentService:
    """Provide an AttachmentService.

    Args:
        attachment_repo: Attachment repository.
        app_settings: Application settings (used for attachments_dir).

    Returns:
        A configured AttachmentService instance.
    """
    return AttachmentService(
        repo=attachment_repo,
        attachments_dir=app_settings.attachments_dir,
    )

"""Concrete SQLAlchemy repository implementations."""
from __future__ import annotations

import logging

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from issue_workbench.domain.models import (
    ActionItem,
    Attachment,
    Decision,
    Issue,
    Link,
    SourceRecord,
)
from issue_workbench.domain.repositories import (
    AbstractActionItemRepository,
    AbstractAttachmentRepository,
    AbstractDecisionRepository,
    AbstractIssueRepository,
    AbstractLinkRepository,
    AbstractSourceRecordRepository,
)
from issue_workbench.domain.schemas import IssueListParams

logger = logging.getLogger(__name__)


class SQLAlchemyIssueRepository(AbstractIssueRepository):
    """SQLAlchemy-backed implementation of AbstractIssueRepository.

    Attributes:
        db: The active database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialise with a database session.

        Args:
            db: An active SQLAlchemy Session.
        """
        self.db = db

    def get_by_id(self, id: int) -> Issue | None:
        """Retrieve an Issue by primary key.

        Args:
            id: The Issue's primary key.

        Returns:
            The Issue if found, otherwise None.
        """
        return self.db.get(Issue, id)

    def list_all(self) -> list[Issue]:
        """Return all Issues ordered by id.

        Returns:
            All Issue records.
        """
        return self.db.query(Issue).order_by(Issue.id).all()

    def list_filtered(self, params: IssueListParams) -> tuple[list[Issue], int]:
        """Return a filtered, sorted, paginated list of issues and total count.

        Applies optional filters for status, category, priority, issue_type, and
        free-text search across title and description.

        Args:
            params: Filter, sort, and pagination parameters.

        Returns:
            Tuple of (page_items, total_count).
        """
        query = self.db.query(Issue)

        if params.status:
            query = query.filter(Issue.status == params.status.value)
        if params.category:
            query = query.filter(Issue.category == params.category)
        if params.priority:
            query = query.filter(Issue.priority == params.priority.value)
        if params.issue_type:
            query = query.filter(Issue.issue_type == params.issue_type.value)
        if params.search:
            term = f"%{params.search}%"
            query = query.filter(
                or_(
                    Issue.title.ilike(term),
                    Issue.description.ilike(term),
                    Issue.comment.ilike(term),
                )
            )

        total: int = query.count()

        # Sorting
        sort_col = getattr(Issue, params.sort_by, Issue.updated_at)
        if params.sort_dir == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        offset = (params.page - 1) * params.page_size
        items = query.offset(offset).limit(params.page_size).all()
        return items, total

    def search(self, query: str) -> list[Issue]:
        """Full-text search across title, description, and comment.

        Args:
            query: Search string.

        Returns:
            Matching Issue records.
        """
        term = f"%{query}%"
        return (
            self.db.query(Issue)
            .filter(
                or_(
                    Issue.title.ilike(term),
                    Issue.description.ilike(term),
                    Issue.comment.ilike(term),
                )
            )
            .all()
        )

    def save(self, entity: Issue) -> Issue:
        """Persist a new or modified Issue.

        Args:
            entity: The Issue to save.

        Returns:
            The refreshed Issue.
        """
        logger.debug("Saving Issue id=%s title=%r", entity.id, entity.title)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        """Delete an Issue by primary key.

        Args:
            id: The Issue's primary key.

        Returns:
            True if deleted, False if not found.
        """
        entity = self.db.get(Issue, id)
        if entity is None:
            logger.debug("Issue id=%s not found for deletion", id)
            return False
        logger.debug("Deleting Issue id=%s", id)
        self.db.delete(entity)
        self.db.commit()
        return True

    def delete_all(self) -> int:
        """Delete every Issue (cascades to all child records).

        Returns:
            The number of issues deleted.
        """
        count: int = self.db.query(Issue).count()
        self.db.query(Issue).delete(synchronize_session=False)
        self.db.commit()
        logger.info("Deleted all %d issues", count)
        return count


class SQLAlchemyLinkRepository(AbstractLinkRepository):
    """SQLAlchemy-backed implementation of AbstractLinkRepository.

    Attributes:
        db: The active database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialise with a database session.

        Args:
            db: An active SQLAlchemy Session.
        """
        self.db = db

    def get_by_id(self, id: int) -> Link | None:
        """Retrieve a Link by primary key.

        Args:
            id: The Link's primary key.

        Returns:
            The Link if found, otherwise None.
        """
        return self.db.get(Link, id)

    def list_all(self) -> list[Link]:
        """Return all Link records.

        Returns:
            All Link records.
        """
        return self.db.query(Link).all()

    def list_for_issue(self, issue_id: int) -> list[Link]:
        """Return all links for a given issue.

        Args:
            issue_id: The parent Issue identifier.

        Returns:
            List of Link records.
        """
        return self.db.query(Link).filter(Link.issue_id == issue_id).all()

    def save(self, entity: Link) -> Link:
        """Persist a new or modified Link.

        Args:
            entity: The Link to save.

        Returns:
            The refreshed Link.
        """
        logger.debug("Saving Link id=%s issue_id=%s", entity.id, entity.issue_id)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        """Delete a Link by primary key.

        Args:
            id: The Link's primary key.

        Returns:
            True if deleted, False if not found.
        """
        entity = self.db.get(Link, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemyAttachmentRepository(AbstractAttachmentRepository):
    """SQLAlchemy-backed implementation of AbstractAttachmentRepository.

    Attributes:
        db: The active database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialise with a database session.

        Args:
            db: An active SQLAlchemy Session.
        """
        self.db = db

    def get_by_id(self, id: int) -> Attachment | None:
        """Retrieve an Attachment by primary key.

        Args:
            id: The Attachment's primary key.

        Returns:
            The Attachment if found, otherwise None.
        """
        return self.db.get(Attachment, id)

    def list_all(self) -> list[Attachment]:
        """Return all Attachment records.

        Returns:
            All Attachment records.
        """
        return self.db.query(Attachment).all()

    def list_for_issue(self, issue_id: int) -> list[Attachment]:
        """Return all attachments for a given issue.

        Args:
            issue_id: The parent Issue identifier.

        Returns:
            List of Attachment records.
        """
        return self.db.query(Attachment).filter(Attachment.issue_id == issue_id).all()

    def save(self, entity: Attachment) -> Attachment:
        """Persist a new or modified Attachment.

        Args:
            entity: The Attachment to save.

        Returns:
            The refreshed Attachment.
        """
        logger.debug("Saving Attachment id=%s filename=%r", entity.id, entity.filename)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        """Delete an Attachment record by primary key.

        Args:
            id: The Attachment's primary key.

        Returns:
            True if deleted, False if not found.
        """
        entity = self.db.get(Attachment, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemyDecisionRepository(AbstractDecisionRepository):
    """SQLAlchemy-backed implementation of AbstractDecisionRepository.

    Attributes:
        db: The active database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialise with a database session.

        Args:
            db: An active SQLAlchemy Session.
        """
        self.db = db

    def get_by_id(self, id: int) -> Decision | None:
        """Retrieve a Decision by primary key.

        Args:
            id: The Decision's primary key.

        Returns:
            The Decision if found, otherwise None.
        """
        return self.db.get(Decision, id)

    def list_all(self) -> list[Decision]:
        """Return all Decision records.

        Returns:
            All Decision records.
        """
        return self.db.query(Decision).all()

    def list_for_issue(self, issue_id: int) -> list[Decision]:
        """Return all decisions for a given issue.

        Args:
            issue_id: The parent Issue identifier.

        Returns:
            List of Decision records.
        """
        return self.db.query(Decision).filter(Decision.issue_id == issue_id).all()

    def save(self, entity: Decision) -> Decision:
        """Persist a new or modified Decision.

        Args:
            entity: The Decision to save.

        Returns:
            The refreshed Decision.
        """
        logger.debug("Saving Decision id=%s issue_id=%s", entity.id, entity.issue_id)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        """Delete a Decision by primary key.

        Args:
            id: The Decision's primary key.

        Returns:
            True if deleted, False if not found.
        """
        entity = self.db.get(Decision, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemyActionItemRepository(AbstractActionItemRepository):
    """SQLAlchemy-backed implementation of AbstractActionItemRepository.

    Attributes:
        db: The active database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialise with a database session.

        Args:
            db: An active SQLAlchemy Session.
        """
        self.db = db

    def get_by_id(self, id: int) -> ActionItem | None:
        """Retrieve an ActionItem by primary key.

        Args:
            id: The ActionItem's primary key.

        Returns:
            The ActionItem if found, otherwise None.
        """
        return self.db.get(ActionItem, id)

    def list_all(self) -> list[ActionItem]:
        """Return all ActionItem records.

        Returns:
            All ActionItem records.
        """
        return self.db.query(ActionItem).all()

    def list_for_issue(self, issue_id: int) -> list[ActionItem]:
        """Return all action items for a given issue.

        Args:
            issue_id: The parent Issue identifier.

        Returns:
            List of ActionItem records.
        """
        return self.db.query(ActionItem).filter(ActionItem.issue_id == issue_id).all()

    def save(self, entity: ActionItem) -> ActionItem:
        """Persist a new or modified ActionItem.

        Args:
            entity: The ActionItem to save.

        Returns:
            The refreshed ActionItem.
        """
        logger.debug("Saving ActionItem id=%s issue_id=%s", entity.id, entity.issue_id)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        """Delete an ActionItem by primary key.

        Args:
            id: The ActionItem's primary key.

        Returns:
            True if deleted, False if not found.
        """
        entity = self.db.get(ActionItem, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemySourceRecordRepository(AbstractSourceRecordRepository):
    """SQLAlchemy-backed implementation of AbstractSourceRecordRepository.

    Attributes:
        db: The active database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialise with a database session.

        Args:
            db: An active SQLAlchemy Session.
        """
        self.db = db

    def get_by_id(self, id: int) -> SourceRecord | None:
        """Retrieve a SourceRecord by primary key.

        Args:
            id: The SourceRecord's primary key.

        Returns:
            The SourceRecord if found, otherwise None.
        """
        return self.db.get(SourceRecord, id)

    def get_by_issue_id(self, issue_id: int) -> SourceRecord | None:
        """Retrieve the SourceRecord for the given issue.

        Args:
            issue_id: The parent Issue identifier.

        Returns:
            The SourceRecord if it exists, otherwise None.
        """
        return (
            self.db.query(SourceRecord).filter(SourceRecord.issue_id == issue_id).first()
        )

    def list_all(self) -> list[SourceRecord]:
        """Return all SourceRecord entries.

        Returns:
            All SourceRecord records.
        """
        return self.db.query(SourceRecord).all()

    def save(self, entity: SourceRecord) -> SourceRecord:
        """Persist a new or modified SourceRecord.

        Args:
            entity: The SourceRecord to save.

        Returns:
            The refreshed SourceRecord.
        """
        logger.debug(
            "Saving SourceRecord id=%s issue_id=%s", entity.id, entity.issue_id
        )
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        """Delete a SourceRecord by primary key.

        Args:
            id: The SourceRecord's primary key.

        Returns:
            True if deleted, False if not found.
        """
        entity = self.db.get(SourceRecord, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True

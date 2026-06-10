"""Abstract repository interfaces for Issue Log Workbench."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from issue_workbench.domain.models import (
    ActionItem,
    Attachment,
    Decision,
    Issue,
    Link,
    SourceRecord,
)
from issue_workbench.domain.schemas import IssueListParams

T = TypeVar("T")


class AbstractRepository(ABC, Generic[T]):
    """Generic repository interface defining standard CRUD operations.

    Type Args:
        T: The entity type managed by this repository.
    """

    @abstractmethod
    def get_by_id(self, id: int) -> T | None:
        """Retrieve a single entity by its primary key.

        Args:
            id: The primary key to look up.

        Returns:
            The entity if found, otherwise None.
        """

    @abstractmethod
    def list_all(self) -> list[T]:
        """Return all entities managed by this repository.

        Returns:
            A list of all entities (may be empty).
        """

    @abstractmethod
    def save(self, entity: T) -> T:
        """Persist a new or modified entity.

        Args:
            entity: The entity to create or update.

        Returns:
            The persisted entity, refreshed from the database.
        """

    @abstractmethod
    def delete(self, id: int) -> bool:
        """Remove an entity by primary key.

        Args:
            id: The primary key of the entity to remove.

        Returns:
            True if the entity was found and deleted, False otherwise.
        """


class AbstractIssueRepository(AbstractRepository[Issue]):
    """Repository interface for Issue entities with filtering and search.

    Extends AbstractRepository with issue-specific query operations.
    """

    @abstractmethod
    def list_filtered(self, params: IssueListParams) -> tuple[list[Issue], int]:
        """Return a filtered, sorted, paginated list of issues and total count.

        Args:
            params: Filter, sort, and pagination parameters.

        Returns:
            A tuple of (page_items, total_count).
        """

    @abstractmethod
    def search(self, query: str) -> list[Issue]:
        """Full-text search across issue title, description, and comment.

        Args:
            query: The search string to match.

        Returns:
            Issues that contain the query string in any searchable field.
        """

    @abstractmethod
    def delete_all(self) -> int:
        """Delete every Issue and its child records.

        Returns:
            The number of issues deleted.
        """


class AbstractLinkRepository(AbstractRepository[Link]):
    """Repository interface for Link entities."""

    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[Link]:
        """Return all links attached to the given issue.

        Args:
            issue_id: The parent issue identifier.

        Returns:
            List of Link records for the issue.
        """


class AbstractAttachmentRepository(AbstractRepository[Attachment]):
    """Repository interface for Attachment entities."""

    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[Attachment]:
        """Return all attachments for the given issue.

        Args:
            issue_id: The parent issue identifier.

        Returns:
            List of Attachment records for the issue.
        """


class AbstractDecisionRepository(AbstractRepository[Decision]):
    """Repository interface for Decision entities."""

    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[Decision]:
        """Return all decisions for the given issue.

        Args:
            issue_id: The parent issue identifier.

        Returns:
            List of Decision records for the issue.
        """


class AbstractActionItemRepository(AbstractRepository[ActionItem]):
    """Repository interface for ActionItem entities."""

    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[ActionItem]:
        """Return all action items for the given issue.

        Args:
            issue_id: The parent issue identifier.

        Returns:
            List of ActionItem records for the issue.
        """


class AbstractSourceRecordRepository(AbstractRepository[SourceRecord]):
    """Repository interface for SourceRecord entities."""

    @abstractmethod
    def get_by_issue_id(self, issue_id: int) -> SourceRecord | None:
        """Return the source record for the given issue.

        Args:
            issue_id: The parent issue identifier.

        Returns:
            The SourceRecord if it exists, otherwise None.
        """

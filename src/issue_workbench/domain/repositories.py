"""Abstract repository interfaces for Issue Log Workbench — EAV schema."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from issue_workbench.domain.models import (
    ActionItem,
    Attachment,
    Column,
    Decision,
    Issue,
    IssueValue,
    Link,
    SourceRecord,
)
from issue_workbench.domain.schemas import IssueListParams

T = TypeVar("T")


class AbstractRepository(ABC, Generic[T]):
    @abstractmethod
    def get_by_id(self, id: int) -> T | None: ...

    @abstractmethod
    def list_all(self) -> list[T]: ...

    @abstractmethod
    def save(self, entity: T) -> T: ...

    @abstractmethod
    def delete(self, id: int) -> bool: ...


class AbstractColumnRepository(AbstractRepository[Column]):
    """Repository for the Column registry."""

    @abstractmethod
    def get_by_name(self, name: str) -> Column | None:
        """Return the Column with this exact name, or None."""

    @abstractmethod
    def get_or_create(self, name: str) -> Column:
        """Return existing Column or create a new one, auto-detecting col_type."""

    @abstractmethod
    def list_ordered(self) -> list[Column]:
        """Return all Columns ordered by display_order, then id."""

    @abstractmethod
    def update_type(self, id: int, col_type: str) -> Column | None:
        """Change the rendering type of a column."""


class AbstractIssueRepository(AbstractRepository[Issue]):
    """Repository for Issue entities with EAV value management."""

    @abstractmethod
    def list_filtered(self, params: IssueListParams) -> tuple[list[Issue], int]:
        """Return filtered, sorted, paginated issues and total count."""

    @abstractmethod
    def set_value(self, issue: Issue, column: Column, value: str) -> None:
        """Upsert one IssueValue cell (issue × column → value)."""

    @abstractmethod
    def delete_all(self) -> int:
        """Delete every Issue (cascades to IssueValues and child records)."""


class AbstractLinkRepository(AbstractRepository[Link]):
    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[Link]: ...


class AbstractAttachmentRepository(AbstractRepository[Attachment]):
    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[Attachment]: ...


class AbstractDecisionRepository(AbstractRepository[Decision]):
    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[Decision]: ...


class AbstractActionItemRepository(AbstractRepository[ActionItem]):
    @abstractmethod
    def list_for_issue(self, issue_id: int) -> list[ActionItem]: ...


class AbstractSourceRecordRepository(AbstractRepository[SourceRecord]):
    @abstractmethod
    def get_by_issue_id(self, issue_id: int) -> SourceRecord | None: ...

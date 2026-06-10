"""Issue CRUD and lifecycle management service."""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

from issue_workbench.domain.enums import IssueStatus
from issue_workbench.domain.models import ActionItem, Decision, Issue, Link
from issue_workbench.domain.repositories import (
    AbstractActionItemRepository,
    AbstractDecisionRepository,
    AbstractIssueRepository,
    AbstractLinkRepository,
)
from issue_workbench.domain.schemas import (
    ActionItemCreate,
    ActionItemUpdate,
    DecisionCreate,
    IssueCreate,
    IssueListParams,
    IssueUpdate,
    LinkCreate,
)

logger = logging.getLogger(__name__)

# Valid lifecycle transitions: current_status → set of allowed next statuses.
VALID_TRANSITIONS: dict[IssueStatus, set[IssueStatus]] = {
    IssueStatus.IMPORTED: {IssueStatus.TRIAGED},
    IssueStatus.TRIAGED: {IssueStatus.IN_REVIEW},
    IssueStatus.IN_REVIEW: {IssueStatus.BLOCKED, IssueStatus.RESOLVED},
    IssueStatus.BLOCKED: {IssueStatus.IN_REVIEW},
    IssueStatus.RESOLVED: {IssueStatus.CLOSED},
    IssueStatus.CLOSED: {IssueStatus.REOPENED},
    IssueStatus.REOPENED: {IssueStatus.IN_REVIEW},
}

_URL_PATTERN = re.compile(r'https?://[^\s<>"\'{}|\\^`\[\]]+')


class IssueService:
    """Service providing full CRUD operations and lifecycle management for Issues.

    Attributes:
        issue_repo: Repository for Issue persistence.
        link_repo: Repository for Link persistence.
        decision_repo: Repository for Decision persistence.
        action_repo: Repository for ActionItem persistence.
    """

    def __init__(
        self,
        issue_repo: AbstractIssueRepository,
        link_repo: AbstractLinkRepository,
        decision_repo: AbstractDecisionRepository,
        action_repo: AbstractActionItemRepository,
    ) -> None:
        """Initialise the issue service with its required repositories.

        Args:
            issue_repo: Issue repository.
            link_repo: Link repository.
            decision_repo: Decision repository.
            action_repo: ActionItem repository.
        """
        self.issue_repo = issue_repo
        self.link_repo = link_repo
        self.decision_repo = decision_repo
        self.action_repo = action_repo

    # ------------------------------------------------------------------
    # Issue CRUD
    # ------------------------------------------------------------------

    def get_issue(self, id: int) -> Issue | None:
        """Retrieve a single Issue by primary key.

        Args:
            id: The Issue's primary key.

        Returns:
            The Issue if found, otherwise None.
        """
        return self.issue_repo.get_by_id(id)

    def list_issues(self, params: IssueListParams) -> tuple[list[Issue], int]:
        """Return a filtered, sorted, paginated list of issues.

        Args:
            params: Filter, sort, and pagination parameters.

        Returns:
            Tuple of (page_items, total_count).
        """
        return self.issue_repo.list_filtered(params)

    def create_issue(self, data: IssueCreate) -> Issue:
        """Create and persist a new Issue.

        Args:
            data: Validated IssueCreate schema.

        Returns:
            The persisted Issue.
        """
        logger.info("Creating issue title=%r", data.title)
        issue = Issue(**data.model_dump())
        return self.issue_repo.save(issue)

    def update_issue(self, id: int, data: IssueUpdate) -> Issue | None:
        """Update fields of an existing Issue.

        Sets updated_at to the current UTC time for every update.

        Args:
            id: The Issue's primary key.
            data: Partial update data.

        Returns:
            The updated Issue, or None if not found.
        """
        issue = self.issue_repo.get_by_id(id)
        if issue is None:
            logger.debug("Issue id=%s not found for update", id)
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(issue, field, value)
        issue.updated_at = datetime.now(timezone.utc)

        logger.info("Updating Issue id=%s fields=%s", id, list(update_data.keys()))
        return self.issue_repo.save(issue)

    def clear_all_issues(self) -> int:
        """Delete every issue from the database.

        Returns:
            The number of issues deleted.
        """
        logger.info("Clearing all issues")
        return self.issue_repo.delete_all()

    def delete_issue(self, id: int) -> bool:
        """Delete an Issue and all its child records.

        Args:
            id: The Issue's primary key.

        Returns:
            True if deleted, False if not found.
        """
        logger.info("Deleting Issue id=%s", id)
        return self.issue_repo.delete(id)

    # ------------------------------------------------------------------
    # Status lifecycle
    # ------------------------------------------------------------------

    def transition_issue(self, id: int, new_status: IssueStatus) -> Issue | None:
        """Transition an Issue to a new lifecycle status.

        Validates the transition against VALID_TRANSITIONS. Sets resolved_at
        when the issue moves to RESOLVED.

        Args:
            id: The Issue's primary key.
            new_status: The target status.

        Returns:
            The updated Issue after the transition.

        Raises:
            ValueError: If the transition from the current status to new_status
                is not permitted.
        """
        issue = self.issue_repo.get_by_id(id)
        if issue is None:
            return None

        current = IssueStatus(issue.status)
        allowed = VALID_TRANSITIONS.get(current, set())

        if new_status not in allowed:
            raise ValueError(
                f"Cannot transition from {current.value!r} to {new_status.value!r}. "
                f"Allowed: {[s.value for s in allowed]}"
            )

        issue.status = new_status.value
        issue.updated_at = datetime.now(timezone.utc)

        if new_status == IssueStatus.RESOLVED:
            issue.resolved_at = datetime.now(timezone.utc)
            logger.info("Issue id=%s resolved at %s", id, issue.resolved_at)

        logger.info("Issue id=%s transitioned %s → %s", id, current.value, new_status.value)
        return self.issue_repo.save(issue)

    # ------------------------------------------------------------------
    # Links
    # ------------------------------------------------------------------

    def add_link(self, issue_id: int, data: LinkCreate) -> Link:
        """Attach a new link to an issue.

        Args:
            issue_id: The parent Issue's primary key.
            data: Link creation data.

        Returns:
            The persisted Link record.
        """
        logger.info("Adding link to Issue id=%s url=%r", issue_id, data.url)
        link = Link(issue_id=issue_id, **data.model_dump())
        return self.link_repo.save(link)

    def remove_link(self, link_id: int) -> bool:
        """Remove a link by its primary key.

        Args:
            link_id: The Link's primary key.

        Returns:
            True if deleted, False if not found.
        """
        return self.link_repo.delete(link_id)

    # ------------------------------------------------------------------
    # Decisions
    # ------------------------------------------------------------------

    def add_decision(self, issue_id: int, data: DecisionCreate) -> Decision:
        """Record a new decision for an issue.

        Args:
            issue_id: The parent Issue's primary key.
            data: Decision creation data.

        Returns:
            The persisted Decision record.
        """
        logger.info("Adding decision to Issue id=%s", issue_id)
        decision = Decision(issue_id=issue_id, **data.model_dump())
        return self.decision_repo.save(decision)

    def remove_decision(self, decision_id: int) -> bool:
        """Remove a decision record by its primary key.

        Args:
            decision_id: The Decision's primary key.

        Returns:
            True if deleted, False if not found.
        """
        return self.decision_repo.delete(decision_id)

    # ------------------------------------------------------------------
    # Action items
    # ------------------------------------------------------------------

    def add_action_item(self, issue_id: int, data: ActionItemCreate) -> ActionItem:
        """Add a next-action item to an issue.

        Args:
            issue_id: The parent Issue's primary key.
            data: ActionItem creation data.

        Returns:
            The persisted ActionItem record.
        """
        logger.info("Adding action item to Issue id=%s title=%r", issue_id, data.title)
        item = ActionItem(issue_id=issue_id, **data.model_dump())
        return self.action_repo.save(item)

    def update_action_item(
        self, id: int, data: ActionItemUpdate
    ) -> ActionItem | None:
        """Update fields of an existing ActionItem.

        Args:
            id: The ActionItem's primary key.
            data: Partial update data.

        Returns:
            The updated ActionItem, or None if not found.
        """
        item = self.action_repo.get_by_id(id)
        if item is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        return self.action_repo.save(item)

    def remove_action_item(self, action_id: int) -> bool:
        """Remove an action item by its primary key.

        Args:
            action_id: The ActionItem's primary key.

        Returns:
            True if deleted, False if not found.
        """
        return self.action_repo.delete(action_id)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    def extract_urls(text: str) -> list[str]:
        """Extract all HTTP/HTTPS URLs from a text string.

        Uses a permissive regex that captures most URL forms found in plain
        text, comments, and Markdown (FR-019).

        Args:
            text: The source text to scan.

        Returns:
            Ordered list of unique URL strings found in the text.
        """
        if not text:
            return []
        matches = _URL_PATTERN.findall(text)
        # Deduplicate while preserving order
        seen: set[str] = set()
        unique: list[str] = []
        for url in matches:
            if url not in seen:
                seen.add(url)
                unique.append(url)
        return unique

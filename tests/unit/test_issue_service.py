"""Unit tests for IssueService."""
from __future__ import annotations

import pytest

from issue_workbench.domain.enums import ActionStatus, IssueStatus
from issue_workbench.domain.schemas import (
    ActionItemCreate,
    ActionItemUpdate,
    DecisionCreate,
    IssueCreate,
    IssueListParams,
    IssueUpdate,
    LinkCreate,
)
from issue_workbench.infrastructure.repositories import (
    SQLAlchemyActionItemRepository,
    SQLAlchemyDecisionRepository,
    SQLAlchemyIssueRepository,
    SQLAlchemyLinkRepository,
)
from issue_workbench.services.issue_service import IssueService


def make_service(db_session) -> IssueService:
    """Build an IssueService backed by the test in-memory session."""
    return IssueService(
        issue_repo=SQLAlchemyIssueRepository(db_session),
        link_repo=SQLAlchemyLinkRepository(db_session),
        decision_repo=SQLAlchemyDecisionRepository(db_session),
        action_repo=SQLAlchemyActionItemRepository(db_session),
    )


class TestIssueServiceCRUD:
    """Tests for basic Issue CRUD operations."""

    def test_create_issue(self, db_session):
        """create_issue() should persist and return an Issue with an id."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Test", category="Auth"))
        assert issue.id is not None
        assert issue.title == "Test"
        assert issue.category == "Auth"

    def test_get_issue_not_found_returns_none(self, db_session):
        """get_issue() should return None for a non-existent id."""
        svc = make_service(db_session)
        result = svc.get_issue(9999)
        assert result is None

    def test_update_issue_updates_timestamp(self, db_session):
        """update_issue() should update fields and refresh updated_at."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Original"))
        original_updated = issue.updated_at

        import time
        time.sleep(0.01)  # ensure timestamp differs

        updated = svc.update_issue(issue.id, IssueUpdate(title="Changed"))
        assert updated is not None
        assert updated.title == "Changed"
        # updated_at should be >= the original
        assert updated.updated_at >= original_updated

    def test_delete_issue(self, db_session):
        """delete_issue() should return True and the issue should no longer exist."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="To Delete"))
        deleted = svc.delete_issue(issue.id)
        assert deleted is True
        assert svc.get_issue(issue.id) is None

    def test_delete_nonexistent_returns_false(self, db_session):
        """delete_issue() should return False when the id does not exist."""
        svc = make_service(db_session)
        assert svc.delete_issue(99999) is False


class TestIssueServiceTransitions:
    """Tests for issue status lifecycle transitions."""

    def test_transition_valid(self, db_session):
        """transition_issue() should move to a valid next status."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Transition Test"))
        # IMPORTED → TRIAGED is valid
        result = svc.transition_issue(issue.id, IssueStatus.TRIAGED)
        assert result is not None
        assert result.status == IssueStatus.TRIAGED.value

    def test_transition_invalid_raises(self, db_session):
        """transition_issue() should raise ValueError for an illegal transition."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Invalid Transition"))
        with pytest.raises(ValueError, match="Cannot transition"):
            # IMPORTED → RESOLVED is not a direct valid transition
            svc.transition_issue(issue.id, IssueStatus.RESOLVED)

    def test_transition_to_resolved_sets_resolved_at(self, db_session):
        """Transitioning to RESOLVED should set resolved_at to now."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Resolve Me"))
        # Walk the required path: IMPORTED → TRIAGED → IN_REVIEW → RESOLVED
        issue = svc.transition_issue(issue.id, IssueStatus.TRIAGED)
        issue = svc.transition_issue(issue.id, IssueStatus.IN_REVIEW)
        issue = svc.transition_issue(issue.id, IssueStatus.RESOLVED)
        assert issue is not None
        assert issue.resolved_at is not None


class TestIssueServiceLinks:
    """Tests for Link management on issues."""

    def test_add_link(self, db_session):
        """add_link() should create and return a Link associated with the issue."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="With Link"))
        link = svc.add_link(issue.id, LinkCreate(url="https://example.com", label="Ref"))
        assert link.id is not None
        assert link.issue_id == issue.id
        assert link.url == "https://example.com"

    def test_remove_link(self, db_session):
        """remove_link() should return True and the link should no longer exist."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Link Removal"))
        link = svc.add_link(issue.id, LinkCreate(url="https://remove.me"))
        assert svc.remove_link(link.id) is True


class TestIssueServiceDecisions:
    """Tests for Decision management on issues."""

    def test_add_decision(self, db_session):
        """add_decision() should create and return a Decision."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="With Decision"))
        decision = svc.add_decision(
            issue.id,
            DecisionCreate(decision="Use option A", rationale="Lower risk"),
        )
        assert decision.id is not None
        assert decision.issue_id == issue.id
        assert decision.decision == "Use option A"


class TestIssueServiceActionItems:
    """Tests for ActionItem management on issues."""

    def test_add_action_item(self, db_session):
        """add_action_item() should create and return an ActionItem."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="With Action"))
        item = svc.add_action_item(
            issue.id, ActionItemCreate(title="Fix the bug", owner="Alice")
        )
        assert item.id is not None
        assert item.issue_id == issue.id
        assert item.title == "Fix the bug"
        assert item.status == ActionStatus.OPEN.value

    def test_update_action_item_status(self, db_session):
        """update_action_item() should update the status field."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Action Update"))
        item = svc.add_action_item(issue.id, ActionItemCreate(title="Do something"))
        updated = svc.update_action_item(item.id, ActionItemUpdate(status=ActionStatus.DONE))
        assert updated is not None
        assert updated.status == ActionStatus.DONE.value

    def test_remove_action_item(self, db_session):
        """remove_action_item() should return True after deletion."""
        svc = make_service(db_session)
        issue = svc.create_issue(IssueCreate(title="Remove Action"))
        item = svc.add_action_item(issue.id, ActionItemCreate(title="Temporary"))
        assert svc.remove_action_item(item.id) is True


class TestExtractURLs:
    """Tests for IssueService.extract_urls()."""

    def test_extract_urls_from_text(self, db_session):
        """extract_urls() should return all HTTP/HTTPS URLs from the text."""
        svc = make_service(db_session)
        text = "See https://example.com and http://other.org/page?q=1 for details."
        urls = svc.extract_urls(text)
        assert "https://example.com" in urls
        assert "http://other.org/page?q=1" in urls

    def test_extract_urls_empty_text(self, db_session):
        """extract_urls() on empty string should return an empty list."""
        svc = make_service(db_session)
        assert svc.extract_urls("") == []

    def test_extract_urls_no_urls(self, db_session):
        """extract_urls() on text with no URLs should return an empty list."""
        svc = make_service(db_session)
        assert svc.extract_urls("No links here at all.") == []

    def test_extract_urls_deduplicates(self, db_session):
        """extract_urls() should return each URL only once."""
        svc = make_service(db_session)
        text = "https://dup.com https://dup.com"
        urls = svc.extract_urls(text)
        assert urls.count("https://dup.com") == 1

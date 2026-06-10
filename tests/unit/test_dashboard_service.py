"""Unit tests for DashboardService."""
from __future__ import annotations

from issue_workbench.domain.enums import IssueStatus
from issue_workbench.domain.schemas import IssueCreate
from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository
from issue_workbench.services.dashboard_service import DashboardService
from issue_workbench.services.issue_service import IssueService


def make_issue_svc(db_session) -> IssueService:
    """Helper to build an IssueService for test setup."""
    from issue_workbench.infrastructure.repositories import (
        SQLAlchemyActionItemRepository,
        SQLAlchemyDecisionRepository,
        SQLAlchemyLinkRepository,
    )
    return IssueService(
        issue_repo=SQLAlchemyIssueRepository(db_session),
        link_repo=SQLAlchemyLinkRepository(db_session),
        decision_repo=SQLAlchemyDecisionRepository(db_session),
        action_repo=SQLAlchemyActionItemRepository(db_session),
    )


def make_dashboard_svc(db_session) -> DashboardService:
    """Build a DashboardService backed by the test in-memory session."""
    return DashboardService(issue_repo=SQLAlchemyIssueRepository(db_session))


class TestDashboardService:
    """Tests for DashboardService.get_summary()."""

    def test_empty_dashboard_returns_zeros(self, db_session):
        """get_summary() on an empty database should return all zero counts."""
        svc = make_dashboard_svc(db_session)
        summary = svc.get_summary()
        assert summary.total == 0
        assert summary.by_status == {}
        assert summary.by_category == {}
        assert summary.by_type == {}
        assert summary.recently_updated == []

    def test_dashboard_counts_by_status(self, db_session):
        """get_summary() should count issues per status correctly."""
        issue_svc = make_issue_svc(db_session)
        issue_svc.create_issue(IssueCreate(title="I1", status=IssueStatus.IMPORTED))
        issue_svc.create_issue(IssueCreate(title="I2", status=IssueStatus.IMPORTED))
        issue_svc.create_issue(IssueCreate(title="I3", status=IssueStatus.TRIAGED))

        svc = make_dashboard_svc(db_session)
        summary = svc.get_summary()

        assert summary.total == 3
        assert summary.by_status.get("imported", 0) == 2
        assert summary.by_status.get("triaged", 0) == 1

    def test_dashboard_counts_by_category(self, db_session):
        """get_summary() should group issues by category."""
        issue_svc = make_issue_svc(db_session)
        issue_svc.create_issue(IssueCreate(title="A1", category="Auth"))
        issue_svc.create_issue(IssueCreate(title="A2", category="Auth"))
        issue_svc.create_issue(IssueCreate(title="P1", category="Perf"))

        svc = make_dashboard_svc(db_session)
        summary = svc.get_summary()
        assert summary.by_category.get("Auth", 0) == 2
        assert summary.by_category.get("Perf", 0) == 1

    def test_dashboard_recent_issues_limit(self, db_session):
        """get_summary() should return at most 10 recently updated issues."""
        issue_svc = make_issue_svc(db_session)
        for i in range(15):
            issue_svc.create_issue(IssueCreate(title=f"Issue {i}"))

        svc = make_dashboard_svc(db_session)
        summary = svc.get_summary()
        assert len(summary.recently_updated) <= 10
        assert summary.total == 15

    def test_dashboard_counts_by_type(self, db_session):
        """get_summary() should group issues by issue_type."""
        from issue_workbench.domain.enums import IssueType
        issue_svc = make_issue_svc(db_session)
        issue_svc.create_issue(IssueCreate(title="B1", issue_type=IssueType.BUG))
        issue_svc.create_issue(IssueCreate(title="B2", issue_type=IssueType.BUG))
        issue_svc.create_issue(IssueCreate(title="Q1", issue_type=IssueType.QUESTION))

        svc = make_dashboard_svc(db_session)
        summary = svc.get_summary()
        assert summary.by_type.get("bug", 0) == 2
        assert summary.by_type.get("question", 0) == 1

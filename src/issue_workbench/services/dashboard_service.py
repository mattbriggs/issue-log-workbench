"""Dashboard service — compute aggregated summary statistics."""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from issue_workbench.domain.enums import IssueStatus
from issue_workbench.domain.models import Issue
from issue_workbench.domain.repositories import AbstractIssueRepository
from issue_workbench.domain.schemas import DashboardSummary, IssueListParams, IssueRead

logger = logging.getLogger(__name__)


class DashboardService:
    """Service that computes aggregated counts and recent activity for the dashboard.

    Attributes:
        issue_repo: Repository used to query Issue data.
    """

    def __init__(self, issue_repo: AbstractIssueRepository) -> None:
        """Initialise the dashboard service.

        Args:
            issue_repo: Issue repository implementation.
        """
        self.issue_repo = issue_repo

    def get_summary(self) -> DashboardSummary:
        """Compute dashboard summary counts and recently updated issues.

        Fetches all issues and aggregates counts by status, category, and type.
        Also retrieves the 10 most recently updated issues for the activity feed.

        Returns:
            DashboardSummary with total, by_status, by_category, by_type dicts
            and the 10 most recently updated issues.
        """
        logger.debug("Computing dashboard summary")

        all_issues = self.issue_repo.list_all()
        total = len(all_issues)

        by_status: dict[str, int] = {}
        by_category: dict[str, int] = {}
        by_type: dict[str, int] = {}

        for issue in all_issues:
            # by_status
            by_status[issue.status] = by_status.get(issue.status, 0) + 1

            # by_category
            cat = issue.category or "Uncategorized"
            by_category[cat] = by_category.get(cat, 0) + 1

            # by_type
            by_type[issue.issue_type] = by_type.get(issue.issue_type, 0) + 1

        # Recently updated — sort in Python, take top 10
        sorted_issues = sorted(
            all_issues,
            key=lambda i: i.updated_at,
            reverse=True,
        )
        recently_updated = [
            IssueRead.model_validate(issue) for issue in sorted_issues[:10]
        ]

        summary = DashboardSummary(
            total=total,
            by_status=by_status,
            by_category=by_category,
            by_type=by_type,
            recently_updated=recently_updated,
        )
        logger.debug(
            "Dashboard summary: total=%d statuses=%s", total, list(by_status.keys())
        )
        return summary

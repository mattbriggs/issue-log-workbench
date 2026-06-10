"""Dashboard service — aggregated summary statistics for EAV schema."""
from __future__ import annotations

import logging

from issue_workbench.domain.repositories import AbstractColumnRepository, AbstractIssueRepository
from issue_workbench.domain.schemas import DashboardSummary, IssueRead

logger = logging.getLogger(__name__)

# Column names (case-insensitive) used for the three dashboard groupings.
_STATUS_NAMES = {"status", "state"}
_CATEGORY_NAMES = {"category", "cat", "area", "module"}
_TYPE_NAMES = {"type", "issue type", "issuetype", "kind"}


def _first_col_match(col_names: list[str], candidates: set[str]) -> str | None:
    for name in col_names:
        if name.lower().strip() in candidates:
            return name
    return None


class DashboardService:
    def __init__(
        self,
        issue_repo: AbstractIssueRepository,
        col_repo: AbstractColumnRepository,
    ) -> None:
        self.issue_repo = issue_repo
        self.col_repo = col_repo

    def get_summary(self) -> DashboardSummary:
        all_issues = self.issue_repo.list_all()
        total = len(all_issues)

        columns = self.col_repo.list_ordered()
        col_names = [c.name for c in columns]

        status_col = _first_col_match(col_names, _STATUS_NAMES)
        category_col = _first_col_match(col_names, _CATEGORY_NAMES)
        type_col = _first_col_match(col_names, _TYPE_NAMES)

        by_status: dict[str, int] = {}
        by_category: dict[str, int] = {}
        by_type: dict[str, int] = {}

        for issue in all_issues:
            vals = issue.values
            if status_col:
                v = vals.get(status_col) or "—"
                by_status[v] = by_status.get(v, 0) + 1
            if category_col:
                v = vals.get(category_col) or "—"
                by_category[v] = by_category.get(v, 0) + 1
            if type_col:
                v = vals.get(type_col) or "—"
                by_type[v] = by_type.get(v, 0) + 1

        sorted_issues = sorted(all_issues, key=lambda i: i.updated_at, reverse=True)
        recently_updated = [_issue_to_read(i) for i in sorted_issues[:10]]

        return DashboardSummary(
            total=total,
            by_status=by_status,
            by_category=by_category,
            by_type=by_type,
            recently_updated=recently_updated,
        )


def _issue_to_read(issue) -> IssueRead:
    from issue_workbench.domain.schemas import (
        ActionItemRead, AttachmentRead, DecisionRead, LinkRead,
    )
    return IssueRead(
        id=issue.id,
        source_file=issue.source_file,
        source_sheet=issue.source_sheet,
        source_row=issue.source_row,
        created_at=issue.created_at,
        updated_at=issue.updated_at,
        values=issue.values,
        links=[LinkRead.model_validate(l) for l in (issue.links or [])],
        attachments=[AttachmentRead.model_validate(a) for a in (issue.attachments or [])],
        decisions=[DecisionRead.model_validate(d) for d in (issue.decisions or [])],
        action_items=[ActionItemRead.model_validate(ai) for ai in (issue.action_items or [])],
    )

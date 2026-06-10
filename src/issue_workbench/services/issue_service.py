"""Issue CRUD and lifecycle management service — EAV schema."""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

from issue_workbench.domain.models import ActionItem, Decision, Issue, Link
from issue_workbench.domain.repositories import (
    AbstractActionItemRepository,
    AbstractColumnRepository,
    AbstractDecisionRepository,
    AbstractIssueRepository,
    AbstractLinkRepository,
)
from issue_workbench.domain.schemas import (
    ActionItemCreate,
    ActionItemUpdate,
    DecisionCreate,
    IssueListParams,
    LinkCreate,
)

logger = logging.getLogger(__name__)

_URL_PATTERN = re.compile(r'https?://[^\s<>"\'{}|\\^`\[\]]+')


class IssueService:
    def __init__(
        self,
        issue_repo: AbstractIssueRepository,
        col_repo: AbstractColumnRepository,
        link_repo: AbstractLinkRepository,
        decision_repo: AbstractDecisionRepository,
        action_repo: AbstractActionItemRepository,
    ) -> None:
        self.issue_repo = issue_repo
        self.col_repo = col_repo
        self.link_repo = link_repo
        self.decision_repo = decision_repo
        self.action_repo = action_repo

    # ------------------------------------------------------------------
    # Issue CRUD
    # ------------------------------------------------------------------

    def get_issue(self, id: int) -> Issue | None:
        return self.issue_repo.get_by_id(id)

    def list_issues(self, params: IssueListParams) -> tuple[list[Issue], int]:
        return self.issue_repo.list_filtered(params)

    def create_issue(self, values: dict[str, str], source_file: str | None = None,
                     source_sheet: str | None = None, source_row: int | None = None) -> Issue:
        issue = Issue(source_file=source_file, source_sheet=source_sheet, source_row=source_row)
        saved = self.issue_repo.save(issue)
        self._write_values(saved, values)
        self.issue_repo.save(saved)  # persist updated_at after flush
        return self.issue_repo.get_by_id(saved.id)

    def update_issue(self, id: int, values: dict[str, str]) -> Issue | None:
        issue = self.issue_repo.get_by_id(id)
        if issue is None:
            return None
        self._write_values(issue, values)
        issue.updated_at = datetime.now(timezone.utc)
        self.issue_repo.save(issue)
        return self.issue_repo.get_by_id(id)

    def _write_values(self, issue: Issue, values: dict[str, str]) -> None:
        for col_name, value in values.items():
            if not col_name:
                continue
            col = self.col_repo.get_or_create(col_name)
            self.issue_repo.set_value(issue, col, str(value) if value is not None else "")

    def clear_all_issues(self) -> int:
        return self.issue_repo.delete_all()

    def delete_issue(self, id: int) -> bool:
        return self.issue_repo.delete(id)

    # ------------------------------------------------------------------
    # Links
    # ------------------------------------------------------------------

    def add_link(self, issue_id: int, data: LinkCreate) -> Link:
        link = Link(issue_id=issue_id, **data.model_dump())
        return self.link_repo.save(link)

    def remove_link(self, link_id: int) -> bool:
        return self.link_repo.delete(link_id)

    # ------------------------------------------------------------------
    # Decisions
    # ------------------------------------------------------------------

    def add_decision(self, issue_id: int, data: DecisionCreate) -> Decision:
        decision = Decision(issue_id=issue_id, **data.model_dump())
        return self.decision_repo.save(decision)

    def remove_decision(self, decision_id: int) -> bool:
        return self.decision_repo.delete(decision_id)

    # ------------------------------------------------------------------
    # Action items
    # ------------------------------------------------------------------

    def add_action_item(self, issue_id: int, data: ActionItemCreate) -> ActionItem:
        item = ActionItem(issue_id=issue_id, **data.model_dump())
        return self.action_repo.save(item)

    def update_action_item(self, id: int, data: ActionItemUpdate) -> ActionItem | None:
        item = self.action_repo.get_by_id(id)
        if item is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        return self.action_repo.save(item)

    def remove_action_item(self, action_id: int) -> bool:
        return self.action_repo.delete(action_id)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    def extract_urls(text: str) -> list[str]:
        if not text:
            return []
        matches = _URL_PATTERN.findall(text)
        seen: set[str] = set()
        unique: list[str] = []
        for url in matches:
            if url not in seen:
                seen.add(url)
                unique.append(url)
        return unique

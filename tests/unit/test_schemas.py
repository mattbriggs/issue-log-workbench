"""Unit tests for Pydantic schemas."""
import pytest
from pydantic import ValidationError

from issue_workbench.domain.enums import IssueStatus, IssueType, Priority
from issue_workbench.domain.schemas import (
    DashboardSummary,
    ImportOptions,
    IssueCreate,
    IssueListParams,
    IssueUpdate,
)


class TestIssueCreate:
    """Tests for the IssueCreate schema."""

    def test_defaults(self):
        """IssueCreate should have sensible defaults for all optional fields."""
        issue = IssueCreate()
        assert issue.title == ""
        assert issue.status == IssueStatus.IMPORTED
        assert issue.priority == Priority.UNKNOWN
        assert issue.issue_type == IssueType.OTHER
        assert issue.category is None
        assert issue.description is None

    def test_with_values(self):
        """IssueCreate should accept all valid field values."""
        issue = IssueCreate(
            title="Test Issue",
            category="Auth",
            status=IssueStatus.TRIAGED,
            priority=Priority.HIGH,
            issue_type=IssueType.BUG,
            description="Something is broken.",
        )
        assert issue.title == "Test Issue"
        assert issue.status == IssueStatus.TRIAGED

    def test_title_max_length(self):
        """Title exceeding 500 characters should raise a ValidationError."""
        with pytest.raises(ValidationError):
            IssueCreate(title="x" * 501)

    def test_invalid_status(self):
        """An invalid status string should raise a ValidationError."""
        with pytest.raises(ValidationError):
            IssueCreate(status="totally_invalid")


class TestIssueUpdate:
    """Tests for the IssueUpdate schema."""

    def test_all_fields_optional(self):
        """IssueUpdate with no arguments should instantiate without error."""
        update = IssueUpdate()
        assert update.title is None
        assert update.status is None
        assert update.priority is None

    def test_partial_update(self):
        """IssueUpdate should accept a subset of fields."""
        update = IssueUpdate(title="Updated Title", priority=Priority.CRITICAL)
        assert update.title == "Updated Title"
        assert update.priority == Priority.CRITICAL
        assert update.status is None

    def test_model_dump_exclude_unset(self):
        """model_dump with exclude_unset=True should only include set fields."""
        update = IssueUpdate(title="Only Title")
        dumped = update.model_dump(exclude_unset=True)
        assert "title" in dumped
        assert "status" not in dumped


class TestDashboardSummary:
    """Tests for the DashboardSummary schema."""

    def test_defaults(self):
        """DashboardSummary with no arguments should have zero counts."""
        summary = DashboardSummary()
        assert summary.total == 0
        assert summary.by_status == {}
        assert summary.by_category == {}
        assert summary.by_type == {}
        assert summary.recently_updated == []

    def test_construction_with_data(self):
        """DashboardSummary should hold provided count dicts correctly."""
        summary = DashboardSummary(
            total=5,
            by_status={"imported": 3, "triaged": 2},
            by_category={"Auth": 5},
            by_type={"bug": 4, "question": 1},
        )
        assert summary.total == 5
        assert summary.by_status["imported"] == 3


class TestImportOptions:
    """Tests for the ImportOptions schema."""

    def test_defaults(self):
        """ImportOptions defaults should all be empty/None."""
        opts = ImportOptions()
        assert opts.filename == ""
        assert opts.sheet_name is None
        assert opts.column_map == {}

    def test_with_column_map(self):
        """ImportOptions should accept a custom column_map."""
        opts = ImportOptions(
            filename="issues.csv",
            column_map={"Issue Title": "title", "Sev": "priority"},
        )
        assert opts.column_map["Issue Title"] == "title"


class TestIssueListParams:
    """Tests for the IssueListParams schema."""

    def test_defaults(self):
        """IssueListParams should default to page=1, page_size=50."""
        params = IssueListParams()
        assert params.page == 1
        assert params.page_size == 50
        assert params.sort_by == "updated_at"
        assert params.sort_dir == "desc"

    def test_page_must_be_positive(self):
        """page must be >= 1."""
        with pytest.raises(ValidationError):
            IssueListParams(page=0)

    def test_page_size_upper_bound(self):
        """page_size must be <= 500."""
        with pytest.raises(ValidationError):
            IssueListParams(page_size=501)

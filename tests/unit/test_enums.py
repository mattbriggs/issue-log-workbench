"""Unit tests for domain enumerations."""
import pytest

from issue_workbench.domain.enums import (
    TERMINAL_STATUSES,
    ActionStatus,
    IssueStatus,
    IssueType,
    LinkType,
    Priority,
)


class TestIssueStatus:
    """Tests for the IssueStatus enumeration."""

    def test_all_values_accessible(self):
        """All expected IssueStatus values should be present."""
        expected = {
            "imported", "triaged", "in_review", "blocked",
            "resolved", "closed", "reopened",
        }
        actual = {s.value for s in IssueStatus}
        assert actual == expected

    def test_string_coercion(self):
        """IssueStatus should be constructable from its string value."""
        assert IssueStatus("imported") == IssueStatus.IMPORTED
        assert IssueStatus("in_review") == IssueStatus.IN_REVIEW

    def test_is_str_subclass(self):
        """IssueStatus values should compare equal to plain strings."""
        assert IssueStatus.CLOSED == "closed"
        assert IssueStatus.RESOLVED == "resolved"

    def test_invalid_value_raises(self):
        """Constructing IssueStatus from an unknown string should raise ValueError."""
        with pytest.raises(ValueError):
            IssueStatus("unknown_status")


class TestPriority:
    """Tests for the Priority enumeration."""

    def test_all_values_accessible(self):
        """All expected Priority values should be present."""
        expected = {"critical", "high", "medium", "low", "unknown"}
        actual = {p.value for p in Priority}
        assert actual == expected

    def test_string_coercion(self):
        """Priority should be constructable from its string value."""
        assert Priority("critical") == Priority.CRITICAL
        assert Priority("unknown") == Priority.UNKNOWN

    def test_is_str_subclass(self):
        """Priority values should compare equal to plain strings."""
        assert Priority.HIGH == "high"


class TestIssueType:
    """Tests for the IssueType enumeration."""

    def test_all_values_accessible(self):
        """All expected IssueType values should be present."""
        expected = {"bug", "question", "blocker", "improvement", "task", "other"}
        actual = {t.value for t in IssueType}
        assert actual == expected

    def test_string_coercion(self):
        """IssueType should be constructable from its string value."""
        assert IssueType("bug") == IssueType.BUG


class TestLinkType:
    """Tests for the LinkType enumeration."""

    def test_all_values_accessible(self):
        """All expected LinkType values should be present."""
        expected = {"reference", "related", "duplicate", "blocks", "blocked_by", "external"}
        actual = {lt.value for lt in LinkType}
        assert actual == expected


class TestActionStatus:
    """Tests for the ActionStatus enumeration."""

    def test_all_values_accessible(self):
        """All expected ActionStatus values should be present."""
        expected = {"open", "in_progress", "done", "cancelled"}
        actual = {a.value for a in ActionStatus}
        assert actual == expected


class TestTerminalStatuses:
    """Tests for the TERMINAL_STATUSES constant."""

    def test_closed_is_terminal(self):
        """CLOSED should be in TERMINAL_STATUSES."""
        assert IssueStatus.CLOSED in TERMINAL_STATUSES

    def test_resolved_is_not_terminal(self):
        """RESOLVED should not be in TERMINAL_STATUSES — it can still be closed."""
        assert IssueStatus.RESOLVED not in TERMINAL_STATUSES

    def test_is_frozenset(self):
        """TERMINAL_STATUSES should be a frozenset (immutable)."""
        assert isinstance(TERMINAL_STATUSES, frozenset)

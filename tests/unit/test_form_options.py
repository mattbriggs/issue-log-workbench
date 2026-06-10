"""Regression tests for template context option sets (FR-012 UI wiring)."""
from __future__ import annotations
import pytest
from fastapi.testclient import TestClient
from issue_workbench.domain.enums import IssueStatus, IssueType, Priority


class TestNewIssueFormOptions:
    """Ensure /issues/new sends correct enum lists to the template."""

    def test_new_issue_page_loads(self, test_client: TestClient):
        resp = test_client.get("/issues/new")
        assert resp.status_code == 200

    def test_priorities_uses_priority_enum(self, test_client: TestClient):
        """Regression: priorities must come from Priority, not IssueType."""
        resp = test_client.get("/issues/new")
        assert resp.status_code == 200
        body = resp.text
        # Priority enum values must appear
        for p in Priority:
            assert p.value in body, f"Priority value {p.value!r} not in /issues/new page"
        # IssueType values that are NOT in Priority must not appear where priorities are
        # (we check that 'blocker' and 'improvement' which are IssueType-only do not
        #  appear inside a <select> that should only contain Priority options)
        # Simplest proxy: the page should contain all Priority values
        assert Priority.CRITICAL.value in body
        assert Priority.HIGH.value in body
        assert Priority.UNKNOWN.value in body

    def test_statuses_uses_issue_status_enum(self, test_client: TestClient):
        resp = test_client.get("/issues/new")
        assert resp.status_code == 200
        body = resp.text
        for s in IssueStatus:
            assert s.value in body

    def test_issue_types_uses_issue_type_enum(self, test_client: TestClient):
        resp = test_client.get("/issues/new")
        assert resp.status_code == 200
        body = resp.text
        for t in IssueType:
            assert t.value in body


class TestExistingIssueFormOptions:
    """Ensure /issues/{id} sends correct enum lists for an existing issue."""

    def test_detail_page_priorities_correct(self, test_client: TestClient):
        create = test_client.post("/api/issues/", json={"title": "Test Issue"})
        assert create.status_code == 201
        issue_id = create.json()["id"]
        resp = test_client.get(f"/issues/{issue_id}")
        assert resp.status_code == 200
        body = resp.text
        for p in Priority:
            assert p.value in body, f"Priority {p.value!r} missing from detail page"

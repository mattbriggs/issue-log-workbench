"""Integration tests for the /api/issues routes."""
from __future__ import annotations

import pytest


class TestListIssues:
    """Tests for GET /api/issues/."""

    def test_list_issues_empty(self, test_client):
        """GET /api/issues/ on an empty database should return 200 with zero items."""
        response = test_client.get("/api/issues/")
        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 0
        assert body["items"] == []


class TestCreateIssue:
    """Tests for POST /api/issues/."""

    def test_create_issue_returns_201(self, test_client):
        """POST /api/issues/ with valid data should return 201 and the new issue."""
        response = test_client.post(
            "/api/issues/",
            json={"title": "API Test Issue", "category": "Test"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["title"] == "API Test Issue"
        assert body["id"] is not None

    def test_get_issue_returns_issue(self, test_client):
        """GET /api/issues/{id} should return the previously created issue."""
        create_resp = test_client.post(
            "/api/issues/", json={"title": "Fetch Me"}
        )
        issue_id = create_resp.json()["id"]

        response = test_client.get(f"/api/issues/{issue_id}")
        assert response.status_code == 200
        assert response.json()["title"] == "Fetch Me"

    def test_get_nonexistent_issue_returns_404(self, test_client):
        """GET /api/issues/99999 should return 404."""
        response = test_client.get("/api/issues/99999")
        assert response.status_code == 404


class TestUpdateIssue:
    """Tests for PUT /api/issues/{id}."""

    def test_update_issue(self, test_client):
        """PUT /api/issues/{id} should update the specified fields."""
        create_resp = test_client.post(
            "/api/issues/", json={"title": "Original Title"}
        )
        issue_id = create_resp.json()["id"]

        update_resp = test_client.put(
            f"/api/issues/{issue_id}",
            json={"title": "Updated Title", "category": "NewCat"},
        )
        assert update_resp.status_code == 200
        body = update_resp.json()
        assert body["title"] == "Updated Title"
        assert body["category"] == "NewCat"


class TestDeleteIssue:
    """Tests for DELETE /api/issues/{id}."""

    def test_delete_issue_returns_204(self, test_client):
        """DELETE /api/issues/{id} should return 204 and the issue should be gone."""
        create_resp = test_client.post(
            "/api/issues/", json={"title": "Delete Me"}
        )
        issue_id = create_resp.json()["id"]

        delete_resp = test_client.delete(f"/api/issues/{issue_id}")
        assert delete_resp.status_code == 204

        get_resp = test_client.get(f"/api/issues/{issue_id}")
        assert get_resp.status_code == 404


class TestFilterIssues:
    """Tests for filtering via GET /api/issues/."""

    def test_filter_issues_by_status(self, test_client):
        """GET /api/issues/?status=triaged should only return triaged issues."""
        test_client.post("/api/issues/", json={"title": "Imp1", "status": "imported"})
        test_client.post("/api/issues/", json={"title": "Triaged1", "status": "triaged"})
        test_client.post("/api/issues/", json={"title": "Triaged2", "status": "triaged"})

        response = test_client.get("/api/issues/?status=triaged")
        body = response.json()
        assert body["total"] == 2
        for item in body["items"]:
            assert item["status"] == "triaged"


class TestIssueLinks:
    """Tests for Link sub-resources."""

    def test_add_link_to_issue(self, test_client):
        """POST /api/issues/{id}/links should create and return a Link."""
        create_resp = test_client.post(
            "/api/issues/", json={"title": "Link Owner"}
        )
        issue_id = create_resp.json()["id"]

        link_resp = test_client.post(
            f"/api/issues/{issue_id}/links",
            json={"url": "https://example.com", "label": "Ref", "link_type": "reference"},
        )
        assert link_resp.status_code == 201
        body = link_resp.json()
        assert body["url"] == "https://example.com"
        assert body["issue_id"] == issue_id


class TestIssueTransition:
    """Tests for POST /api/issues/{id}/transition."""

    def test_transition_issue_status(self, test_client):
        """POST /api/issues/{id}/transition with a valid status should update it."""
        create_resp = test_client.post(
            "/api/issues/", json={"title": "Transition Me"}
        )
        issue_id = create_resp.json()["id"]
        # IMPORTED → TRIAGED is valid
        trans_resp = test_client.post(
            f"/api/issues/{issue_id}/transition",
            json={"status": "triaged"},
        )
        assert trans_resp.status_code == 200
        assert trans_resp.json()["status"] == "triaged"

    def test_invalid_transition_returns_400(self, test_client):
        """POST with an illegal transition should return 400."""
        create_resp = test_client.post(
            "/api/issues/", json={"title": "Bad Transition"}
        )
        issue_id = create_resp.json()["id"]
        # IMPORTED → RESOLVED is not valid
        trans_resp = test_client.post(
            f"/api/issues/{issue_id}/transition",
            json={"status": "resolved"},
        )
        assert trans_resp.status_code == 400

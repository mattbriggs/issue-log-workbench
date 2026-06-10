"""Integration tests for the /api/dashboard route."""
from __future__ import annotations


class TestDashboardAPI:
    """Tests for GET /api/dashboard/."""

    def test_dashboard_endpoint_returns_summary(self, test_client):
        """GET /api/dashboard/ should return a DashboardSummary structure."""
        response = test_client.get("/api/dashboard/")
        assert response.status_code == 200
        body = response.json()
        assert "total" in body
        assert "by_status" in body
        assert "by_category" in body
        assert "by_type" in body
        assert "recently_updated" in body

    def test_dashboard_reflects_created_issues(self, test_client):
        """GET /api/dashboard/ total should match the number of created issues."""
        test_client.post("/api/issues/", json={"title": "D1"})
        test_client.post("/api/issues/", json={"title": "D2"})

        response = test_client.get("/api/dashboard/")
        body = response.json()
        assert body["total"] >= 2

    def test_dashboard_empty_database(self, test_client):
        """GET /api/dashboard/ on an empty database should return total=0."""
        response = test_client.get("/api/dashboard/")
        body = response.json()
        assert body["total"] == 0
        assert body["recently_updated"] == []

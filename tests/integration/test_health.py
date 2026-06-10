"""Integration tests for the health endpoint."""
from __future__ import annotations


class TestHealthEndpoint:
    def test_health_returns_200(self, test_client):
        resp = test_client.get("/health")
        assert resp.status_code == 200

    def test_health_has_status_ok(self, test_client):
        data = test_client.get("/health").json()
        assert data["status"] == "ok"

    def test_health_has_db_ok(self, test_client):
        data = test_client.get("/health").json()
        assert data["db"] == "ok"

    def test_health_has_version(self, test_client):
        data = test_client.get("/health").json()
        assert "version" in data

"""Integration tests for the /api/exports route."""
from __future__ import annotations


class TestExportsAPI:
    """Tests for GET /api/exports/."""

    def _create_issue(self, test_client, title: str = "Export Issue") -> dict:
        """Helper to create an issue via the API."""
        resp = test_client.post("/api/issues/", json={"title": title})
        return resp.json()

    def test_export_csv_returns_file(self, test_client):
        """GET /api/exports/?format=csv should return a CSV attachment."""
        self._create_issue(test_client)
        response = test_client.get("/api/exports/?format=csv")
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")
        assert "attachment" in response.headers.get("content-disposition", "")
        assert "issues_export.csv" in response.headers.get("content-disposition", "")

    def test_export_markdown_returns_file(self, test_client):
        """GET /api/exports/?format=markdown should return a Markdown attachment."""
        self._create_issue(test_client, title="Markdown Export Issue")
        response = test_client.get("/api/exports/?format=markdown")
        assert response.status_code == 200
        content_type = response.headers.get("content-type", "")
        assert "markdown" in content_type or "text" in content_type
        body = response.content.decode("utf-8")
        assert "Markdown Export Issue" in body

    def test_export_xlsx_returns_file(self, test_client):
        """GET /api/exports/?format=xlsx should return an XLSX attachment."""
        self._create_issue(test_client)
        response = test_client.get("/api/exports/?format=xlsx")
        assert response.status_code == 200
        assert "spreadsheetml" in response.headers.get("content-type", "")

    def test_export_invalid_format_returns_400(self, test_client):
        """GET /api/exports/?format=pdf should return 400."""
        response = test_client.get("/api/exports/?format=pdf")
        assert response.status_code == 400

    def test_export_empty_db_returns_file(self, test_client):
        """Exporting with no issues should still return a valid file (header-only CSV)."""
        response = test_client.get("/api/exports/?format=csv")
        assert response.status_code == 200
        content = response.content.decode("utf-8")
        # Should at least have headers row
        assert "title" in content

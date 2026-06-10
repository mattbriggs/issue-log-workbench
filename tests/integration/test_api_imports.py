"""Integration tests for the /api/imports route."""
from __future__ import annotations

import io

import pytest


class TestImportAPI:
    """Tests for POST /api/imports/."""

    def test_import_csv_file(self, test_client, sample_csv_path):
        """POST /api/imports/ with a valid CSV should return ImportResult."""
        with open(sample_csv_path, "rb") as f:
            response = test_client.post(
                "/api/imports/",
                files={"file": ("issues.csv", f, "text/csv")},
            )
        assert response.status_code == 200
        body = response.json()
        assert "created_count" in body
        assert body["created_count"] >= 1

    def test_import_csv_creates_issues_in_db(self, test_client, sample_csv_path):
        """After import, GET /api/issues/ should reflect the newly created issues."""
        with open(sample_csv_path, "rb") as f:
            import_resp = test_client.post(
                "/api/imports/",
                files={"file": ("issues.csv", f, "text/csv")},
            )
        created = import_resp.json()["created_count"]

        list_resp = test_client.get("/api/issues/")
        assert list_resp.json()["total"] == created

    def test_import_unsupported_format_returns_400(self, test_client):
        """POST /api/imports/ with a .json file should return 400."""
        fake_json = io.BytesIO(b'{"data": []}')
        response = test_client.post(
            "/api/imports/",
            files={"file": ("data.json", fake_json, "application/json")},
        )
        assert response.status_code == 400

    def test_import_empty_csv_returns_zero_created(self, test_client, tmp_path):
        """POST /api/imports/ with a header-only CSV should return created_count=0."""
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text("title,category\n")
        with open(csv_file, "rb") as f:
            response = test_client.post(
                "/api/imports/",
                files={"file": ("empty.csv", f, "text/csv")},
            )
        assert response.status_code == 200
        assert response.json()["created_count"] == 0

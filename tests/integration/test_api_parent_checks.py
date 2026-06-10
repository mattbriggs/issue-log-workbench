"""Integration tests for parent-existence checks on nested resources."""
from __future__ import annotations
import pytest

NONEXISTENT = 99999


class TestLinkParentCheck:
    def test_add_link_to_missing_issue_returns_404(self, test_client):
        resp = test_client.post(f"/api/issues/{NONEXISTENT}/links", json={"url": "https://x.com"})
        assert resp.status_code == 404

    def test_list_attachments_missing_issue_returns_404(self, test_client):
        resp = test_client.get(f"/api/issues/{NONEXISTENT}/attachments/")
        assert resp.status_code == 404

class TestDecisionParentCheck:
    def test_add_decision_to_missing_issue_returns_404(self, test_client):
        resp = test_client.post(
            f"/api/issues/{NONEXISTENT}/decisions",
            json={"decision": "Do X", "rationale": "Because"}
        )
        assert resp.status_code == 404

class TestActionParentCheck:
    def test_add_action_to_missing_issue_returns_404(self, test_client):
        resp = test_client.post(
            f"/api/issues/{NONEXISTENT}/actions",
            json={"title": "Fix it", "owner": "Alice"}
        )
        assert resp.status_code == 404

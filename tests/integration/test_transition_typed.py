"""Integration tests for typed transition request schema."""


class TestTypedTransition:
    def _create(self, client):
        r = client.post("/api/issues/", json={"title": "Typed Transition"})
        assert r.status_code == 201
        return r.json()["id"]

    def test_transition_with_typed_body(self, test_client):
        iid = self._create(test_client)
        resp = test_client.post(f"/api/issues/{iid}/transition", json={"status": "triaged"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "triaged"

    def test_transition_missing_status_returns_422(self, test_client):
        iid = self._create(test_client)
        resp = test_client.post(f"/api/issues/{iid}/transition", json={})
        assert resp.status_code == 422

    def test_transition_invalid_status_returns_422(self, test_client):
        iid = self._create(test_client)
        resp = test_client.post(f"/api/issues/{iid}/transition", json={"status": "flying"})
        assert resp.status_code == 422

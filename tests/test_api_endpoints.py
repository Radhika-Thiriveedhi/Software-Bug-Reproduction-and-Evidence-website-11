"""Integration tests for ReproCase JSON health and analytics APIs."""

from __future__ import annotations

from tests.conftest import login_client, report_bug_post


def test_health_and_workspace_summary_endpoints(client, sample_users, sample_project):
    h = client.get("/health")
    assert h.status_code == 200 and h.get_json()["status"] == "ok"

    assert client.get("/api/summary").status_code == 302
    login_client(client, "tester@test.local")
    s = client.get("/api/summary")
    assert s.status_code == 200 and "avg_confidence" in s.get_json()

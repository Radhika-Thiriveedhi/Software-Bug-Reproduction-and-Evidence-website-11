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



def test_project_bug_evidence_and_notification_apis(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    report_bug_post(client, sample_project.id, "API test defect entry title")
    with app.app_context():
        bid = Bug.query.first().id

    ps = client.get(f"/api/projects/{sample_project.id}/summary")
    assert ps.status_code == 200 and ps.get_json()["project_key"] == "EMP"

    bd = client.get(f"/api/bugs/{bid}/dossier")
    assert bd.status_code == 200 and bd.get_json()["id"] == bid

    bf = client.get(f"/api/bugs/filter?project_id={sample_project.id}")
    assert bf.status_code == 200 and bf.get_json()["count"] >= 1

    ev = client.get("/api/evidence/summary")
    assert ev.status_code == 200 and "by_type" in ev.get_json()

    ns = client.get("/api/notifications/summary")
    assert ns.status_code == 200 and "unread" in ns.get_json()

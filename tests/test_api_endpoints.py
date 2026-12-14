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


def test_json_report_download_valid_payload(client, app, sample_users, sample_project):
    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'JSON export smoke check title', severity='Medium')
    r = client.get('/reports/download/json')
    assert r.status_code == 200 and b'avg_confidence_score' in r.data

def test_bug_dossier_and_project_summary_404(client, sample_users):
    login_client(client, 'tester@test.local')
    assert client.get('/api/bugs/999999/dossier').status_code == 404
    assert client.get('/api/projects/999999/summary').status_code == 404

def test_api_evidence_summary_filters_by_bug_id(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'Filter evidence test bug')
    with app.app_context():
        bid = Bug.query.first().id
    res = client.get(f'/api/evidence/summary?bug_id={bid}')
    assert res.status_code == 200 and res.get_json()['total'] == 0

def test_api_notifications_summary_requires_auth(client):
    assert client.get('/api/notifications/summary').status_code == 302

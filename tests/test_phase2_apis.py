"""Phase 2 API tests for bug history timeline and reproduction stats."""

from __future__ import annotations

from tests.conftest import login_client, report_bug_post


def test_api_bug_history_and_404(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    report_bug_post(client, sample_project.id, "Timeline API verification bug")
    with app.app_context():
        bid = Bug.query.first().id

    ok = client.get(f"/api/bugs/{bid}/history")
    assert ok.status_code == 200
    assert ok.get_json()["summary"]["total_events"] >= 1
    assert client.get("/api/bugs/999999/history").status_code == 404

def test_api_reproduction_stats_returns_metrics(client, sample_users, sample_project):
    login_client(client, 'tester@test.local')
    res = client.get('/api/reproduction/stats')
    assert res.status_code == 200 and 'avg_steps_per_bug' in res.get_json()

def test_reproduction_stats_redirects_anonymous(client):
    assert client.get('/api/reproduction/stats').status_code == 302

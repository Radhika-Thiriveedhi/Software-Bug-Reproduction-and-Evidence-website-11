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

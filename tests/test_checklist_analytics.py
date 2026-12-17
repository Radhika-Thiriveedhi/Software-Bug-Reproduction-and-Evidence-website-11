"""Unit and API tests for reproduction step quality, environment matrix, and badges."""

from __future__ import annotations

from types import SimpleNamespace

from services.environment_service import summarize_project_environments
from services.reproduction_service import has_actionable_repro_sequence, summarize_bug_steps
from tests.conftest import login_client, report_bug_post
from utils.helpers import format_step_count_badge


def test_step_summary_and_actionable_predicate():
    bug = SimpleNamespace(
        steps=[
            SimpleNamespace(expected_result="Loads page", test_data=""),
            SimpleNamespace(expected_result="", test_data="user@demo"),
        ]
    )
    assert summarize_bug_steps(bug) == {"total_steps": 2, "with_expected_result": 1, "with_test_data": 1}
    assert has_actionable_repro_sequence(bug) is True
    assert has_actionable_repro_sequence(SimpleNamespace(steps=[])) is False



def test_summarize_project_environments_and_step_badge():
    bugs = [
        SimpleNamespace(primary_environment=SimpleNamespace(browser="Chrome", os="Windows 11")),
        SimpleNamespace(primary_environment=SimpleNamespace(browser="Firefox", os="Linux")),
        SimpleNamespace(primary_environment=SimpleNamespace(browser="Chrome", os="Linux")),
    ]
    mat = summarize_project_environments(bugs)
    assert mat["browser_count"] == 2 and mat["os_count"] == 2
    assert format_step_count_badge(1) == "1 step"
    assert format_step_count_badge(0) == "0 steps"
    assert format_step_count_badge(-4) == "0 steps"



def test_project_environments_and_step_summary_apis(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Env and step API integration bug",
            "browser": "Edge",
            "os": "Windows 11",
            "step_instruction[]": ["Open tab", "Submit form"],
        },
        follow_redirects=True,
    )
    with app.app_context():
        bid = Bug.query.first().id

    er = client.get(f"/api/projects/{sample_project.id}/environments")
    assert er.status_code == 200 and "Edge" in er.get_json()["unique_browsers"]

    sr = client.get(f"/api/bugs/{bid}/step-summary")
    assert sr.status_code == 200 and sr.get_json()["actionable"] is True



def test_day2_apis_require_login_and_return_404(client, sample_users):
    assert client.get("/api/projects/1/environments").status_code == 302
    assert client.get("/api/bugs/1/step-summary").status_code == 302

    login_client(client, "dev@test.local")
    assert client.get("/api/projects/999999/environments").status_code == 404
    assert client.get("/api/bugs/999999/step-summary").status_code == 404



def test_developer_can_read_checklist_analytics_and_report_summary(client, app, sample_users, sample_project):
    login_client(client, "dev@test.local")
    assert client.get(f"/api/projects/{sample_project.id}/environments").status_code == 200
    assert client.get("/reports/summary").status_code == 200



def test_empty_bugs_environment_matrix_returns_zero_counts():
    assert summarize_project_environments([]) == {
        "unique_browsers": [],
        "unique_os": [],
        "browser_count": 0,
        "os_count": 0,
    }



def test_single_step_bug_is_not_marked_actionable(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    report_bug_post(client, sample_project.id, "Single step bug check", **{"step_instruction[]": ["Only one click"]})
    with app.app_context():
        bid = Bug.query.first().id
    res = client.get(f"/api/bugs/{bid}/step-summary")
    assert res.status_code == 200 and res.get_json()["actionable"] is False

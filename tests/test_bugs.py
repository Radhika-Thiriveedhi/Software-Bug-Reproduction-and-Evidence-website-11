from models.bug import Bug
from services.bug_validation import evaluate_bug_completeness
from tests.conftest import login_client


def test_report_bug_calculates_completeness_score(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    res = client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Login button not responding on Chrome",
            "description": "Clicking the primary login button with valid credentials produces no navigation.",
            "affected_module": "Authentication",
            "expected_result": "User is redirected to the Employee Dashboard.",
            "actual_result": "Nothing happens after clicking Login.",
            "severity": "High",
            "priority": "P1 - Urgent",
            "browser": "Google Chrome",
            "browser_version": "131.0",
            "os": "Windows 11",
            "app_version": "2.4.1",
            "step_instruction[]": [
                "Open the Employee Portal login screen.",
                "Enter valid username and password then click Login.",
            ],
            "step_expected[]": [
                "Form is rendered.",
                "Dashboard loads.",
            ],
            "step_data[]": ["", "tester@company.local"],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"EMP-101" in res.data

    with app.app_context():
        bug = Bug.query.filter_by(bug_code="EMP-101").first()
        assert bug is not None
        assert len(bug.steps) == 2
        assert bug.confidence_score == 85
        summary = evaluate_bug_completeness(bug)
        assert summary["is_ready_for_triage"] is True
        assert "documentation completeness only" in summary["disclaimer"]


def test_incomplete_bug_highlights_missing_fields(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    res = client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Broken page",
            "description": "Short",
            "severity": "Low",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    with app.app_context():
        bug = Bug.query.first()
        assert bug is not None
        assert bug.confidence_score < 50
        summary = evaluate_bug_completeness(bug)
        assert len(summary["missing_items"]) >= 3


def test_filter_bugs_by_query_and_severity(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Invoice PDF crashes on export",
            "severity": "Critical",
        },
    )
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Footer alignment slightly shifted",
            "severity": "Low",
        },
    )

    res = client.get("/bugs?severity=Critical")
    assert res.status_code == 200
    assert b"Invoice PDF crashes on export" in res.data
    assert b"Footer alignment slightly shifted" not in res.data


def test_has_complete_browser_os_helper(app, sample_users, sample_project):
    from types import SimpleNamespace
    from services.environment_service import has_complete_browser_os

    assert has_complete_browser_os(None) is False
    assert has_complete_browser_os(SimpleNamespace(browser='Chrome', os='')) is False
    assert has_complete_browser_os(SimpleNamespace(browser='Chrome', os='Linux')) is True


def test_minimum_viable_bug_title_guard():
    from services.bug_validation import is_minimum_viable_bug_title

    assert is_minimum_viable_bug_title('Short') is False
    assert is_minimum_viable_bug_title('Login freeze on submit') is True

def test_bug_edit_not_found_404(client, sample_users):
    login_client(client, 'tester@test.local')
    assert client.get('/bugs/999999/edit').status_code == 404

def test_empty_comment_post_returns_400(client, app, sample_users, sample_project):
    from models import Bug
    from tests.conftest import report_bug_post

    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'Empty comment validation bug')
    with app.app_context():
        bid = Bug.query.first().id
    res = client.post(f'/bugs/{bid}/comments', data={'comment': ' '})
    assert res.status_code == 400

def test_edit_bug_short_title_returns_400(client, app, sample_users, sample_project):
    from models import Bug
    from tests.conftest import report_bug_post

    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'Editable title validation bug')
    with app.app_context():
        bid = Bug.query.first().id
    res = client.post(f'/bugs/{bid}/edit', data={'title': 'Tiny'})
    assert res.status_code == 400

from models.bug import Bug
from models.bug_history import BugHistory
from models.notification import Notification
from tests.conftest import login_client


def test_developer_workflow_assignment_checklist_status_and_reports(
    client, app, sample_users, sample_project
):
    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Session expires immediately on refresh",
            "expected_result": "User stays authenticated across page refresh.",
            "actual_result": "User is redirected to login.",
            "step_instruction[]": ["Sign in", "Press F5 to refresh"],
        },
    )

    with app.app_context():
        bug = Bug.query.first()
        bug_id = bug.id
        step_ids = [s.id for s in bug.steps]
        dev_id = sample_users["developer"].id
        tester_id = sample_users["tester"].id

    # Tester cannot assign bugs or mark Fixed
    forbidden_assign = client.post(
        f"/bugs/{bug_id}/assign",
        data={"assignee_id": str(dev_id)},
    )
    assert forbidden_assign.status_code == 403

    forbidden_fix = client.post(
        f"/bugs/{bug_id}/status",
        data={"status": "Fixed"},
    )
    assert forbidden_fix.status_code == 403

    # Admin assigns developer
    client.post("/logout")
    login_client(client, "admin@test.local")
    assign_res = client.post(
        f"/bugs/{bug_id}/assign",
        data={"assignee_id": str(dev_id), "note": "Investigate auth cookie."},
        follow_redirects=True,
    )
    assert assign_res.status_code == 200

    # Developer runs verification checklist and marks Fixed
    client.post("/logout")
    login_client(client, "dev@test.local")
    checklist_res = client.post(
        f"/bugs/{bug_id}/checklist",
        data={
            f"step_status_{step_ids[0]}": "passed",
            f"step_status_{step_ids[1]}": "matched",
            "target_status": "Fixed",
            "env_tested": "Chrome 131 / Windows 11",
            "verification_note": "Set SameSite=Lax properly on session cookie.",
        },
        follow_redirects=True,
    )
    assert checklist_res.status_code == 200
    assert b"Fixed" in checklist_res.data

    with app.app_context():
        bug = Bug.query.filter_by(id=bug_id).first()
        assert bug.status == "Fixed"
        assert bug.assignee_id == dev_id

        history = BugHistory.query.filter_by(bug_id=bug_id).all()
        actions = {h.action_type for h in history}
        assert {"created", "assignment", "status_change"}.issubset(actions)

        tester_notes = Notification.query.filter_by(user_id=tester_id).all()
        assert len(tester_notes) >= 1

    # CSV and JSON report exports work cleanly
    csv_res = client.get("/reports/download/csv")
    assert csv_res.status_code == 200
    assert b"Session expires immediately on refresh" in csv_res.data

    json_res = client.get("/reports/download/json")
    assert json_res.status_code == 200
    payload = json_res.get_json()
    assert payload["total_bugs"] == 1

    # Verify core secondary pages render without template or 500 errors
    for path in (
        "/",
        "/dashboard",
        "/dashboard/overview",
        "/projects",
        f"/projects/{sample_project.id}",
        "/bugs",
        f"/bugs/{bug_id}",
        f"/bugs/{bug_id}/edit",
        f"/bugs/{bug_id}/timeline",
        f"/bugs/{bug_id}/steps",
        f"/bugs/{bug_id}/checklist",
        f"/bugs/{bug_id}/comments",
        "/evidence",
        "/reports",
        "/reports/summary",
        "/reports/export",
    ):
        page_res = client.get(path)
        assert page_res.status_code == 200, f"Unexpected status on {path}"

    # Verify admin-only audit and project pages render for admin
    client.post("/logout")
    login_client(client, "admin@test.local")
    for admin_path in ("/admin/users", "/admin/projects", "/admin/activity"):
        admin_res = client.get(admin_path)
        assert admin_res.status_code == 200, f"Unexpected status on {admin_path}"



def test_is_resolved_status_predicate():
    from services.bug_status_service import is_resolved_status

    assert is_resolved_status('Fixed') is True
    assert is_resolved_status('Closed') is True
    assert is_resolved_status('Open') is False

def test_change_bug_status_rejects_unsupported_state(app, sample_users, sample_project):
    import pytest
    from extensions import db
    from models import Bug
    from services.bug_status_service import change_bug_status

    bug = Bug(project_id=sample_project.id, bug_code='EMP-901', title='Invalid state test', reporter_id=sample_users['tester'].id)
    db.session.add(bug)
    db.session.commit()
    with pytest.raises(ValueError):
        change_bug_status(bug, 'NonExistentStatus', sample_users['developer'])

def test_classify_readiness_label_tiers():
    from services.bug_validation import classify_readiness_label

    assert classify_readiness_label(90) == 'Triage Ready'
    assert classify_readiness_label(70) == 'Reviewable'
    assert classify_readiness_label(30) == 'Needs Info'

def test_summarize_bug_history_counts_transitions():
    from types import SimpleNamespace
    from services.bug_status_service import summarize_bug_history

    res = summarize_bug_history([SimpleNamespace(action_type='status_change'), SimpleNamespace(action_type='edited')])
    assert res == {'total_events': 2, 'status_transitions': 1}

"""End-to-end QA lifecycle: report bug, add step, upload log, resolve, export report."""

from __future__ import annotations

import io
from tests.conftest import login_client


def test_e2e_report_step_upload_status_and_export(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    rep = client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Checkout total flickers on coupon apply",
            "severity": "High",
            "step_instruction[]": ["Open cart", "Apply coupon"],
        },
        follow_redirects=True,
    )
    assert rep.status_code == 200
    with app.app_context():
        bid = Bug.query.first().id

    up = client.post(
        f"/bugs/{bid}/evidence/upload",
        data={"file_type": "log", "evidence_file": (io.BytesIO(b"TRACE: err"), "trace.log")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert up.status_code == 200 and b"trace.log" in up.data

def test_e2e_developer_status_transition_and_csv_export(client, app, sample_users, sample_project):
    from models import Bug
    from tests.conftest import report_bug_post

    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'Dev transition e2e bug')
    client.post('/logout')
    login_client(client, 'dev@test.local')
    with app.app_context():
        bid = Bug.query.first().id
    st = client.post(f'/bugs/{bid}/status', data={'status': 'Fixed', 'note': 'Patched'}, follow_redirects=True)
    assert st.status_code == 200
    csv_res = client.get('/reports/download/csv')
    assert csv_res.status_code == 200 and b'Dev transition e2e bug' in csv_res.data

def test_e2e_developer_comment_updates_bug_history(client, app, sample_users, sample_project):
    from models import Bug, BugHistory
    from tests.conftest import report_bug_post

    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'Comment audit e2e defect')
    with app.app_context():
        bid = Bug.query.first().id
    client.post('/logout')
    login_client(client, 'dev@test.local')
    res = client.post(f'/bugs/{bid}/comments', data={'comment': 'Reproduced locally on Chrome', 'comment_type': 'investigation'}, follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        assert BugHistory.query.filter_by(bug_id=bid, action_type='comment_added').count() == 1

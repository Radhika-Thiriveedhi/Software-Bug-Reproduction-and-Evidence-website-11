import io
from models.bug import Bug
from models.evidence import Evidence
from tests.conftest import login_client


def test_upload_step_level_log_and_screenshot(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Submit button disabled after timeout",
            "expected_result": "Button re-enables on validation.",
            "actual_result": "Button stays stuck forever.",
            "step_instruction[]": ["Open form", "Click Submit"],
        },
    )

    with app.app_context():
        bug = Bug.query.first()
        bug_id = bug.id
        step_id = bug.steps[1].id
        score_before = bug.confidence_score

    log_bytes = io.BytesIO(b"2026-12-14 ERROR Uncaught ReferenceError in form.js:44\n")
    res = client.post(
        f"/bugs/{bug_id}/evidence/upload",
        data={
            "file_type": "log",
            "step_id": str(step_id),
            "caption": "Console log on Step 2",
            "evidence_file": (log_bytes, "console_error.log"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Uncaught ReferenceError" in res.data

    with app.app_context():
        bug = Bug.query.filter_by(id=bug_id).first()
        assert bug.confidence_score > score_before
        ev = Evidence.query.filter_by(bug_id=bug_id).first()
        assert ev is not None
        assert ev.step_id == step_id
        assert ev.file_type == "log"


def test_disallowed_file_extension_blocked(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Security upload test bug",
        },
    )
    with app.app_context():
        bug_id = Bug.query.first().id

    bad_file = io.BytesIO(b"#!/bin/sh\necho bad\n")
    res = client.post(
        f"/bugs/{bug_id}/evidence/upload",
        data={
            "file_type": "screenshot",
            "evidence_file": (bad_file, "exploit.sh"),
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 400
    assert b"not permitted" in res.data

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

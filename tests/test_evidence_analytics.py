"""Tests for evidence coverage metrics, triage readiness ratios, and contributor APIs."""

from __future__ import annotations

import io
from types import SimpleNamespace

from services.bug_service import compute_project_triage_ratio, list_critical_unassigned_bugs
from services.evidence_service import compute_bug_evidence_coverage, compute_total_evidence_bytes
from tests.conftest import login_client, report_bug_post
from utils.validators import is_valid_confidence_threshold, is_valid_repo_url


def test_evidence_coverage_and_bytes_unit():
    bug = SimpleNamespace(
        evidence_items=[
            SimpleNamespace(step_id=1, file_type="screenshot", file_size=2048),
            SimpleNamespace(step_id=None, file_type="log", file_size=512),
        ]
    )
    cov = compute_bug_evidence_coverage(bug)
    assert cov == {"total_items": 2, "step_linked_items": 1, "has_log": True, "has_visual": True}
    assert compute_total_evidence_bytes(bug.evidence_items) == 2560



def test_project_triage_ratio_empty_and_populated():
    assert compute_project_triage_ratio([]) == {"total": 0, "triage_ready": 0, "ready_pct": 0.0}
    sample = [SimpleNamespace(confidence_score=90), SimpleNamespace(confidence_score=40)]
    res = compute_project_triage_ratio(sample)
    assert res == {"total": 2, "triage_ready": 1, "ready_pct": 50.0}



def test_triage_metrics_and_evidence_coverage_apis(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    report_bug_post(client, sample_project.id, "Critical unassigned timeout defect", severity="Critical")
    with app.app_context():
        bid = Bug.query.first().id

    tm = client.get(f"/api/projects/{sample_project.id}/triage-metrics")
    assert tm.status_code == 200
    assert len(tm.get_json()["urgent_unassigned"]) >= 1

    ec = client.get(f"/api/bugs/{bid}/evidence-coverage")
    assert ec.status_code == 200 and ec.get_json()["bug_id"] == bid



def test_evidence_coverage_updates_after_log_upload(client, app, sample_users, sample_project):
    from models import Bug

    login_client(client, "tester@test.local")
    report_bug_post(client, sample_project.id, "Upload triggers coverage change")
    with app.app_context():
        bid = Bug.query.first().id

    client.post(
        f"/bugs/{bid}/evidence/upload",
        data={"file_type": "log", "evidence_file": (io.BytesIO(b"ERR line"), "err.log")},
        content_type="multipart/form-data",
    )
    ec = client.get(f"/api/bugs/{bid}/evidence-coverage").get_json()
    assert ec["has_log"] is True and ec["total_bytes"] > 0



def test_triage_and_coverage_auth_and_404(client, sample_users):
    assert client.get("/api/projects/1/triage-metrics").status_code == 302
    assert client.get("/api/bugs/1/evidence-coverage").status_code == 302

    login_client(client, "tester@test.local")
    assert client.get("/api/projects/999999/triage-metrics").status_code == 404
    assert client.get("/api/bugs/999999/evidence-coverage").status_code == 404



def test_repo_url_and_confidence_validators():
    assert is_valid_repo_url("") is True
    assert is_valid_repo_url("https://github.com/org/repo") is True
    assert is_valid_repo_url("javascript:alert(1)") is False
    assert is_valid_confidence_threshold("80") is True
    assert is_valid_confidence_threshold("150") is False



def test_critical_unassigned_limit_clamping(app, sample_users, sample_project):
    from extensions import db
    from models import Bug

    b = Bug(project_id=sample_project.id, bug_code="EMP-950", title="Urgent blocker bug", severity="Critical", reporter_id=sample_users["tester"].id)
    db.session.add(b)
    db.session.commit()
    rows = list_critical_unassigned_bugs(limit=0)
    assert len(rows) == 1

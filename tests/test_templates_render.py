"""Full route render sweep confirming all workspace and public views return HTTP 200."""

from __future__ import annotations

from tests.conftest import login_client, report_bug_post


def test_public_and_authenticated_templates_render_cleanly(client, app, sample_users, sample_project):
    from models import Bug

    for pub in ("/", "/login", "/register"):
        assert client.get(pub).status_code == 200

    login_client(client, "admin@test.local")
    report_bug_post(client, sample_project.id, "Render sweep bug with detailed title")
    with app.app_context():
        bid = Bug.query.first().id

    routes = [
        "/dashboard",
        "/projects",
        f"/projects/{sample_project.id}",
        f"/projects/{sample_project.id}/edit",
        "/bugs",
        "/bugs/report",
        f"/bugs/{bid}",
        f"/bugs/{bid}/edit",
        f"/bugs/{bid}/steps",
        f"/bugs/{bid}/checklist",
        "/evidence",
        f"/bugs/{bid}/evidence/upload",
        "/reports",
        "/reports/summary",
        "/reports/export",
        "/admin/users",
        "/admin/activity",
    ]
    for path in routes:
        res = client.get(path)
        assert res.status_code == 200, f"{path} failed with {res.status_code}"

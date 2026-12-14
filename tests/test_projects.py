from models.project import Project
from tests.conftest import login_client


def test_admin_can_create_project_and_assign_members(client, app, sample_users):
    login_client(client, "admin@test.local")
    res = client.post(
        "/projects/add",
        data={
            "project_name": "Checkout Engine",
            "project_key": "CHK",
            "description": "Cart and payment flows",
            "member_ids": [
                str(sample_users["tester"].id),
                str(sample_users["developer"].id),
            ],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Checkout Engine" in res.data

    with app.app_context():
        proj = Project.query.filter_by(project_key="CHK").first()
        assert proj is not None
        assert len(proj.memberships) == 2


def test_non_admin_cannot_create_project(client, sample_users):
    login_client(client, "tester@test.local")
    res = client.post(
        "/projects/add",
        data={"project_name": "Unauthorized Project", "project_key": "UNAUTH"},
    )
    assert res.status_code == 403


def test_admin_can_edit_project(client, app, sample_users, sample_project):
    login_client(client, "admin@test.local")
    res = client.post(
        f"/projects/{sample_project.id}/edit",
        data={
            "project_name": "Employee Portal v2",
            "description": "Updated description",
            "status": "Active",
            "member_ids": [str(sample_users["developer"].id)],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Employee Portal v2" in res.data

def test_non_admin_cannot_access_add_project_page(client, sample_users):
    login_client(client, 'dev@test.local')
    assert client.get('/projects/add').status_code == 403

def test_list_projects_archived_query_flag(client, sample_users, sample_project):
    login_client(client, 'tester@test.local')
    assert client.get('/projects?archived=1').status_code == 200

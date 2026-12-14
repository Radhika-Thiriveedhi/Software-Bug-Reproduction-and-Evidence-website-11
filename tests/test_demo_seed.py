"""Tests for demo workspace seeding, row diagnostics, and RBAC permission guards."""

from __future__ import annotations

from app import (
    _ensure_runtime_directories,
    create_app,
    is_seed_populated,
    seed_sample_data,
    summarize_workspace_counts,
)
from extensions import db
from tests.conftest import login_client


def test_seed_demo_data_populates_tables_cleanly(tmp_path):
    app = create_app(config_name="testing", seed_demo=False)
    app.config.update(
        UPLOAD_FOLDER=tmp_path / "uploads",
        EXPORT_FOLDER=tmp_path / "exports",
        INSTANCE_DIR=tmp_path / "instance",
    )
    _ensure_runtime_directories(app)
    with app.app_context():
        seed_sample_data(app)
        assert is_seed_populated() is True
        counts = summarize_workspace_counts()
        assert counts["users"] >= 3
        assert counts["projects"] >= 2
        assert counts["bugs"] >= 3
        db.session.remove()
        db.drop_all()



def test_tester_cannot_access_admin_users_console(client, sample_users):
    login_client(client, "tester@test.local")
    res = client.get("/admin/users")
    assert res.status_code == 403
    api_err = client.get("/admin/users", headers={"Accept": "application/json"})
    assert api_err.status_code in (403,)

def test_demo_client_login_redirects_unauthenticated_api(client):
    assert client.get('/api/projects/1/summary').status_code == 302
    assert client.get('/api/bugs/filter').status_code == 302

def test_seed_sample_data_does_not_duplicate_records(tmp_path):
    app = create_app(config_name='testing', seed_demo=False)
    app.config.update(UPLOAD_FOLDER=tmp_path / 'u2', EXPORT_FOLDER=tmp_path / 'e2', INSTANCE_DIR=tmp_path / 'i2')
    _ensure_runtime_directories(app)
    with app.app_context():
        seed_sample_data(app)
        first = summarize_workspace_counts()
        seed_sample_data(app)
        second = summarize_workspace_counts()
        assert first == second and first['users'] >= 3
        db.session.remove()
        db.drop_all()

def test_admin_create_duplicate_email_flashes_error(client, sample_users):
    login_client(client, 'admin@test.local')
    res = client.post('/admin/users', data={'action': 'create_user', 'name': 'Dup', 'email': 'tester@test.local', 'password': 'Password123', 'role': 'tester'}, follow_redirects=True)
    assert res.status_code == 200 and b'already registered' in res.data

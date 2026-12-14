import tempfile
from pathlib import Path
import pytest

from app import create_app
from extensions import db as _db
from models import Project, User


@pytest.fixture()
def app():
    """Create an isolated testing Flask app with temporary uploads/exports and in-memory SQLite."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        test_app = create_app(config_name="testing", seed_demo=False)
        test_app.config.update(
            UPLOAD_FOLDER=tmp_path / "uploads",
            EXPORT_FOLDER=tmp_path / "exports",
            INSTANCE_DIR=tmp_path / "instance",
        )
        for sub in ("screenshots", "videos", "logs", "attachments"):
            (test_app.config["UPLOAD_FOLDER"] / sub).mkdir(parents=True, exist_ok=True)
        test_app.config["EXPORT_FOLDER"].mkdir(parents=True, exist_ok=True)

        with test_app.app_context():
            _db.create_all()
            yield test_app
            _db.session.remove()
            _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def sample_users(app):
    """Create one tester, one developer, and one admin user."""
    admin = User(name="Admin User", email="admin@test.local", role="admin")
    admin.set_password("Secret123")
    tester = User(name="Tester User", email="tester@test.local", role="tester")
    tester.set_password("Secret123")
    dev = User(name="Dev User", email="dev@test.local", role="developer")
    dev.set_password("Secret123")

    _db.session.add_all([admin, tester, dev])
    _db.session.commit()
    return {"admin": admin, "tester": tester, "developer": dev}


@pytest.fixture()
def sample_project(app, sample_users):
    project = Project(
        project_name="Employee Portal",
        project_key="EMP",
        description="HR and login portal",
        created_by=sample_users["admin"].id,
    )
    _db.session.add(project)
    _db.session.commit()
    return project


def login_client(client, email: str, password: str = "Secret123"):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )



def register_user(client, name: str, email: str, role: str = "tester", password: str = "Password123"):
    """Submit /register form with matching password confirmation."""
    return client.post(
        "/register",
        data={
            "name": name,
            "email": email,
            "role": role,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )


def report_bug_post(client, project_id: int, title: str, **extra):
    """Submit minimal /bugs/report form with optional overrides."""
    payload = {"project_id": str(project_id), "title": title, **extra}
    return client.post("/bugs/report", data=payload, follow_redirects=True)

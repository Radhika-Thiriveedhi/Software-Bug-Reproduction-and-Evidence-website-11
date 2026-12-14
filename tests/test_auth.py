from models.user import User
from tests.conftest import login_client


def test_register_and_login_tester(client, app):
    res = client.post(
        "/register",
        data={
            "name": "Priya QA",
            "email": "priya@example.com",
            "role": "tester",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Tester Workbench" in res.data

    with app.app_context():
        user = User.query.filter_by(email="priya@example.com").first()
        assert user is not None
        assert user.role == "tester"


def test_self_registration_cannot_assign_admin_role(client, app):
    res = client.post(
        "/register",
        data={
            "name": "Sneaky User",
            "email": "sneaky@example.com",
            "role": "admin",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    with app.app_context():
        user = User.query.filter_by(email="sneaky@example.com").first()
        assert user is not None
        assert user.role == "tester"


def test_invalid_login_rejected(client, sample_users):
    res = client.post(
        "/login",
        data={"email": "tester@test.local", "password": "WrongPassword"},
    )
    assert res.status_code == 401
    assert b"Invalid email or password" in res.data


def test_admin_route_blocks_non_admin(client, sample_users):
    login_client(client, "tester@test.local")
    res = client.get("/admin/users")
    assert res.status_code == 403

    client.post("/logout")
    login_client(client, "admin@test.local")
    admin_res = client.get("/admin/users")
    assert admin_res.status_code == 200
    assert b"User &amp; Role Administration" in admin_res.data



def test_security_response_headers_applied(client):
    res = client.get("/")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert res.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    assert "camera=()" in (res.headers.get("Permissions-Policy") or "")



def test_login_rejects_backslash_and_external_next_redirects(client, sample_users):
    res = client.post(
        "/login?next=/\\evil.example",
        data={"email": "tester@test.local", "password": "Secret123"},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "evil.example" not in res.headers["Location"]
    assert "/dashboard" in res.headers["Location"]

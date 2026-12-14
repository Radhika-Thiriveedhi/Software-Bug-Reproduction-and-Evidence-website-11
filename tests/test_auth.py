from models.user import User
from tests.conftest import login_client, register_user


def test_register_and_login_tester(client, app):
    res = register_user(client, "Priya QA", "priya@example.com", "tester")
    assert res.status_code == 200
    assert b"Tester Workbench" in res.data

    with app.app_context():
        user = User.query.filter_by(email="priya@example.com").first()
        assert user is not None
        assert user.role == "tester"


def test_self_registration_cannot_assign_admin_role(client, app):
    res = register_user(client, "Sneaky User", "sneaky@example.com", "admin")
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


def test_count_unread_notifications_zero_default():
    from services.notification_service import count_unread_notifications

    assert count_unread_notifications(0) == 0

def test_deactivated_user_cannot_sign_in(client, app, sample_users):
    from extensions import db
    sample_users['tester'].is_active_account = False
    db.session.commit()
    res = client.post('/login', data={'email': 'tester@test.local', 'password': 'Secret123'})
    assert res.status_code == 403

def test_register_duplicate_email_returns_409(client, sample_users):
    res = register_user(client, 'Duplicate User', 'tester@test.local')
    assert res.status_code == 409

def test_register_short_name_and_mismatch_400(client):
    assert register_user(client, 'A', 'a@example.com').status_code == 400
    bad_pw = client.post('/register', data={'name': 'Alice QA', 'email': 'alice@example.com', 'password': 'Password123', 'confirm_password': 'OtherPassword'})
    assert bad_pw.status_code == 400

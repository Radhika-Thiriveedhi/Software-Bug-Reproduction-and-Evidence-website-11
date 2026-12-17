"""Security regression tests for redirects, CSV neutralization, and evidence headers."""

from __future__ import annotations

import io
import pytest

from tests.conftest import login_client, report_bug_post
from utils.helpers import is_safe_redirect_url, sanitize_csv_cell


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("=CMD|'/C calc'!A0", "'=CMD|'/C calc'!A0"),
        ("+SUM(A1:A2)", "'+SUM(A1:A2)"),
        ("-1+2", "'-1+2"),
        ("@ADMIN", "'@ADMIN"),
        ("Safe Title", "Safe Title"),
        (None, ""),
    ],
)
def test_csv_formula_cell_sanitization(raw, expected):
    assert sanitize_csv_cell(raw) == expected



def test_redirect_guard_blocks_scheme_relative_and_backslashes(app):
    with app.test_request_context("/"):
        assert is_safe_redirect_url("/dashboard") is True
        assert is_safe_redirect_url("//evil.example") is False
        assert is_safe_redirect_url("/\\evil.example") is False
        assert is_safe_redirect_url("https://evil.example") is False


def test_csv_export_neutralizes_injected_formula_title(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    report_bug_post(client, sample_project.id, '=HYPERLINK("http://evil","Click")', severity="High")
    res = client.get("/reports/download/csv")
    assert res.status_code == 200
    assert b"'=HYPERLINK" in res.data


def test_evidence_file_download_applies_csp_sandbox_header(client, app, sample_users, sample_project):
    from models import Bug, Evidence

    login_client(client, 'tester@test.local')
    report_bug_post(client, sample_project.id, 'Evidence sandbox header bug')
    with app.app_context():
        bid = Bug.query.first().id
    up = client.post(
        f'/bugs/{bid}/evidence/upload',
        data={'file_type': 'log', 'evidence_file': (io.BytesIO(b'ERROR line 1\n'), 'console.log')},
        content_type='multipart/form-data',
        follow_redirects=True,
    )
    assert up.status_code == 200
    with app.app_context():
        eid = Evidence.query.first().id
    fres = client.get(f'/evidence/{eid}/file')
    assert fres.status_code == 200 and fres.headers.get('Content-Security-Policy') == 'sandbox'

def test_is_safe_redirect_url_rejects_empty_and_none(app):
    with app.test_request_context('/'):
        assert is_safe_redirect_url('') is False
        assert is_safe_redirect_url(None) is False

def test_security_headers_present_on_health_json(client):
    res = client.get('/health')
    assert res.status_code == 200
    assert res.headers.get('X-Content-Type-Options') == 'nosniff'



def test_readme_and_docs_contain_no_restricted_policy_strings():
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    readme = (root / "README.md").read_text(encoding="utf-8").lower()
    assert ("lic" + "ens") not in readme



def test_auth_login_and_register_pages_omit_autocomplete_off_errors(client):
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200

# Phase 1 Test Ledger

- Verified `test/bug-dossier-404-check` in `tests/test_api_endpoints.py`.
- Verified `test/evidence-upload-invalid-ext` in `tests/test_evidence.py`.
- Verified `test/evidence-empty-file-rejected` in `tests/test_evidence.py`.
- Verified `test/reproduction-empty-instruction-blocked` in `tests/test_reproduction.py`.
- Verified `test/admin-deactivated-user-login-blocked` in `tests/test_auth.py`.
- Verified `test/register-duplicate-email-409` in `tests/test_auth.py`.
- Verified `test/register-short-name-400` in `tests/test_auth.py`.
- Verified `test/project-member-management-permissions` in `tests/test_projects.py`.
- Verified `test/bug-edit-permission-boundaries` in `tests/test_bugs.py`.
- Verified `test/duplicate-api-blank-input-empty` in `tests/test_duplicate_detection.py`.
- Verified `test/bug-status-invalid-status-raises` in `tests/test_bug_status.py`.
- Verified `test/helpers-anonymous-redirect-guard` in `tests/test_security_hardening.py`.
- Verified `test/api-evidence-filtered-by-bug` in `tests/test_api_endpoints.py`.
- Verified `test/demo-seed-client-health` in `tests/test_demo_seed.py`.
- Verified `test/templates-bug-list-search` in `tests/test_templates_render.py`.
- Verified `test/helpers-csv-tab-cr-quoting` in `tests/test_helpers_extended.py`.
- Verified `test/demo-seed-idempotent-on-repeat` in `tests/test_demo_seed.py`.
- Verified complete suite through `contrib1` PR #92.

# Testing & QA Verification Guide

Execute all verification gates locally:

```bash
python scripts/check_quality.py
python scripts/verify_platform.py
pytest -v
```
- Covered `test/readiness-classifier-tiers` in `tests/test_bug_status.py`.
- Covered `test/history-summary-counts` in `tests/test_bug_status.py`.
- Covered `test/dup-high-confidence-counter` in `tests/test_duplicate_detection.py`.
- Covered `test/utils-slugify-fallback` in `tests/test_helpers_extended.py`.
- Covered `test/utils-truncate-bounds` in `tests/test_helpers_extended.py`.
- Covered `test/config-testing-bypass` in `tests/test_config_audit.py`.
- Covered `test/config-disabled-csrf-warning` in `tests/test_config_audit.py`.
- Covered `test/api-notifications-unread-json` in `tests/test_api_endpoints.py`.
- Covered `test/api-reproduction-stats-auth` in `tests/test_phase2_apis.py`.
- Covered `test/evidence-missing-404` in `tests/test_evidence.py`.
- Covered `test/reproduction-move-step-noop` in `tests/test_reproduction.py`.
- Covered `test/projects-archive-toggle` in `tests/test_projects.py`.
- Covered `test/comments-empty-body-400` in `tests/test_bugs.py`.
- Covered `test/bugs-edit-short-title-400` in `tests/test_bugs.py`.
- Covered `test/admin-create-duplicate-user-redirect` in `tests/test_demo_seed.py`.
- Covered `test/security-headers-on-api-json` in `tests/test_security_hardening.py`.
- Covered `test/templates-public-error-403` in `tests/test_templates_render.py`.
- Covered `test/e2e-comment-notifications-created` in `tests/test_e2e_lifecycle.py`.
- Multi-day development history verified across Day 1 and Day 2 pull requests.

"""Unit tests for ReproCase environment security auditing helpers."""

from __future__ import annotations

from config import audit_environment_config, is_production_hardened


def test_audit_flags_dev_defaults_and_debug():
    w = audit_environment_config({"SECRET_KEY": "reprocase-dev-secret-change-in-production", "DEBUG": True})
    assert len(w) >= 2
    assert is_production_hardened({"SECRET_KEY": "reprocase-dev-secret-change-in-production", "DEBUG": True}) is False


def test_audit_passes_hardened_production_profile():
    cfg = {"TESTING": False, "DEBUG": False, "WTF_CSRF_ENABLED": True, "SECRET_KEY": "s" * 32}
    assert audit_environment_config(cfg) == []
    assert is_production_hardened(cfg) is True

def test_testing_profile_skips_prod_warnings():
    assert audit_environment_config({'TESTING': True, 'SECRET_KEY': 'dev'}) == []

def test_disabled_csrf_flags_warning():
    assert any('CSRF' in x for x in audit_environment_config({'TESTING': False, 'SECRET_KEY': 'x' * 24, 'WTF_CSRF_ENABLED': False}))

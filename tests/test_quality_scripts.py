"""Automated verification tests for scripts/check_quality.py and scripts/verify_platform.py."""

from __future__ import annotations

from scripts.check_quality import run_quality_checks
from scripts.verify_platform import run_smoke_verification


def test_quality_checks_pass_cleanly():
    assert run_quality_checks() == []


def test_smoke_verification_boots_and_seeds():
    summary = run_smoke_verification()
    assert summary["users"] >= 3
    assert summary["bugs"] >= 3



def test_check_quality_confirms_zero_policy_violations():
    assert len(run_quality_checks()) == 0

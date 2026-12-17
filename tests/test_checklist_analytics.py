"""Unit and API tests for reproduction step quality, environment matrix, and badges."""

from __future__ import annotations

from types import SimpleNamespace

from services.environment_service import summarize_project_environments
from services.reproduction_service import has_actionable_repro_sequence, summarize_bug_steps
from tests.conftest import login_client, report_bug_post
from utils.helpers import format_step_count_badge


def test_step_summary_and_actionable_predicate():
    bug = SimpleNamespace(
        steps=[
            SimpleNamespace(expected_result="Loads page", test_data=""),
            SimpleNamespace(expected_result="", test_data="user@demo"),
        ]
    )
    assert summarize_bug_steps(bug) == {"total_steps": 2, "with_expected_result": 1, "with_test_data": 1}
    assert has_actionable_repro_sequence(bug) is True
    assert has_actionable_repro_sequence(SimpleNamespace(steps=[])) is False

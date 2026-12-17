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



def test_summarize_project_environments_and_step_badge():
    bugs = [
        SimpleNamespace(primary_environment=SimpleNamespace(browser="Chrome", os="Windows 11")),
        SimpleNamespace(primary_environment=SimpleNamespace(browser="Firefox", os="Linux")),
        SimpleNamespace(primary_environment=SimpleNamespace(browser="Chrome", os="Linux")),
    ]
    mat = summarize_project_environments(bugs)
    assert mat["browser_count"] == 2 and mat["os_count"] == 2
    assert format_step_count_badge(1) == "1 step"
    assert format_step_count_badge(0) == "0 steps"
    assert format_step_count_badge(-4) == "0 steps"

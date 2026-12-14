"""Unit tests for utils.helpers, utils.date_helpers, and utils.validators."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from utils.date_helpers import format_datetime, time_ago
from utils.helpers import clamp_percentage, confidence_tier, severity_badge_class, slugify_label, status_badge_class, truncate_summary
from utils.validators import clean_text, validate_email_address, validate_password, validate_project_key



def test_clamping_truncation_slugs_and_badges():
    assert clamp_percentage(120) == 100
    assert clamp_percentage(-4) == 0
    assert clamp_percentage("nan") == 0
    assert truncate_summary("Clean summary", 30) == "Clean summary"
    assert truncate_summary("Very long reproduction summary text", 15).endswith("...")
    assert slugify_label("Checkout Portal v2!") == "checkout-portal-v2"
    assert confidence_tier(85) == ("High Clarity", "sage")
    assert severity_badge_class("Critical") == "tone-rust"
    assert status_badge_class("Fixed") == "tone-sage"


def test_date_formatting_and_validators():
    now = datetime.now(timezone.utc)
    assert time_ago(now - timedelta(seconds=10)) == "just now"
    assert "m ago" in time_ago(now - timedelta(minutes=5))
    assert format_datetime(None) == "—"
    assert validate_email_address("  USER@Example.COM ")[0] is True
    assert validate_password("123")[0] is False
    assert validate_project_key("", "Employee Portal") == "EP"
    assert clean_text("  abc  ", 2) == "ab"

def test_csv_cell_quotes_leading_whitespace_control_chars():
    from utils.helpers import sanitize_csv_cell

    assert sanitize_csv_cell('\tformula') == "'\tformula"
    assert sanitize_csv_cell('\rcmd') == "'\rcmd"

def test_slugify_label_empty_fallback():
    assert slugify_label('!!!', fallback='default-id') == 'default-id'

def test_truncate_summary_small_limit():
    assert truncate_summary('abcdef', limit=3) == 'abcdef'

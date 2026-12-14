"""Unit tests for utils.helpers, utils.date_helpers, and utils.validators."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from utils.date_helpers import format_datetime, time_ago
from utils.helpers import clamp_percentage, confidence_tier, severity_badge_class, slugify_label, status_badge_class, truncate_summary
from utils.validators import clean_text, validate_email_address, validate_password, validate_project_key

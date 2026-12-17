from urllib.parse import urljoin, urlparse
from flask import request


def confidence_tier(score: int) -> tuple[str, str]:
    """Return human-readable readiness tier and semantic tone token (non-blue)."""
    if score >= 80:
        return "High Clarity", "sage"
    if score >= 50:
        return "Needs Detail", "amber"
    return "Incomplete", "rust"


def severity_badge_class(severity: str) -> str:
    mapping = {
        "Critical": "tone-rust",
        "High": "tone-terracotta",
        "Medium": "tone-amber",
        "Low": "tone-pewter",
    }
    return mapping.get(severity, "tone-pewter")


def status_badge_class(status: str) -> str:
    mapping = {
        "Open": "tone-terracotta",
        "Confirmed": "tone-amber",
        "In Progress": "tone-ochre",
        "Fixed": "tone-sage",
        "Unable to Reproduce": "tone-rust",
        "Reopened": "tone-terracotta",
        "Closed": "tone-pewter",
    }
    return mapping.get(status, "tone-pewter")


def is_safe_redirect_url(target: str | None) -> bool:
    """Ensure redirects stay strictly on the current origin without backslash tricks."""
    if not target or not isinstance(target, str):
        return False
    cleaned = target.strip()
    if not cleaned.startswith("/") or cleaned.startswith("//") or "\\" in cleaned:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, cleaned))
    return test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc



def sanitize_csv_cell(value) -> str:
    """Escape formula trigger characters (=, +, -, @, tab, CR) on CSV text cells."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text



def clamp_percentage(value: int | float) -> int:
    """Clamp any numeric score into inclusive [0, 100]."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return 0
    import math
    if not math.isfinite(num):
        return 0
    return max(0, min(100, int(round(num))))


def truncate_summary(text: str | None, limit: int = 90) -> str:
    """Truncate text cleanly with ellipsis when exceeding limit."""
    clean = (text or "").strip()
    if limit < 4 or len(clean) <= limit:
        return clean
    return clean[: limit - 3].rstrip() + "..."



def slugify_label(value: str | None, fallback: str = "report") -> str:
    """Convert text into lowercase ASCII kebab-case identifier."""
    import re

    cleaned = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower()).strip("-")
    return cleaned or fallback



def format_step_count_badge(count: int | None) -> str:
    """Return human-readable singular or plural badge text for step counts."""
    try:
        num = max(0, int(count or 0))
    except (TypeError, ValueError):
        num = 0
    return "1 step" if num == 1 else f"{num} steps"

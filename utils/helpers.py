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

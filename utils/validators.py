import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PROJECT_KEY_PATTERN = re.compile(r"^[A-Z0-9]{2,10}$")


def clean_text(value: str | None, max_length: int | None = None) -> str:
    """Normalize whitespace-trimmed string input safely."""
    text = (value or "").strip()
    if max_length is not None and len(text) > max_length:
        return text[:max_length]
    return text


def validate_email_address(email: str) -> tuple[bool, str]:
    normalized = clean_text(email, 180).lower()
    if not normalized or not EMAIL_PATTERN.match(normalized):
        return False, "Enter a valid email address."
    return True, normalized


def validate_password(password: str) -> tuple[bool, str]:
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if len(password) > 128:
        return False, "Password cannot exceed 128 characters."
    return True, ""


def validate_project_key(key: str, fallback_name: str = "") -> str:
    """Return a clean uppercase 2-10 char key, deriving one from name if omitted."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", (key or "")).upper()
    if PROJECT_KEY_PATTERN.match(cleaned):
        return cleaned
    words = [re.sub(r"[^A-Za-z0-9]", "", w).upper() for w in fallback_name.split() if w]
    if len(words) >= 2:
        derived = "".join(w[0] for w in words[:4])
    elif words:
        derived = words[0][:4]
    else:
        derived = "RC"
    return derived if len(derived) >= 2 else (derived + "PRJ")[:4]



def is_valid_repo_url(url: str | None) -> bool:
    """Validate optional HTTP/HTTPS repository URL strings safely."""
    clean = (url or "").strip()
    if not clean:
        return True
    return clean.startswith("https://") or clean.startswith("http://")



def is_valid_confidence_threshold(value: str | int | None) -> bool:
    """Verify confidence score threshold integers stay inside [0, 100]."""
    try:
        num = int(value)
    except (TypeError, ValueError):
        return False
    return 0 <= num <= 100

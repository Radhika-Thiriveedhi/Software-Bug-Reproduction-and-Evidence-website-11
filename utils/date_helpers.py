from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def format_datetime(dt: datetime | None, fmt: str = "%b %d, %Y · %H:%M") -> str:
    aware = _ensure_aware(dt)
    if not aware:
        return "—"
    return aware.strftime(fmt)


def time_ago(dt: datetime | None) -> str:
    aware = _ensure_aware(dt)
    if not aware:
        return "—"
    seconds = int((utcnow() - aware).total_seconds())
    if seconds < 45:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days < 30:
        return f"{days}d ago"
    return aware.strftime("%b %d, %Y")

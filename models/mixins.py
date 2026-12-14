"""Shared timestamp mixins for ReproCase SQLAlchemy models."""

from __future__ import annotations

from datetime import datetime, timezone

from extensions import db


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Provides immutable created_at column."""

    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)


class MutableTimestampMixin(TimestampMixin):
    """Provides created_at and auto-updating updated_at columns."""

    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

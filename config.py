import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Base configuration for ReproCase."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "reprocase-dev-secret-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'instance' / 'reprocase.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Upload and export directories
    INSTANCE_DIR = BASE_DIR / "instance"
    UPLOAD_FOLDER = BASE_DIR / "uploads"
    EXPORT_FOLDER = BASE_DIR / "exports" / "reports"
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB upload limit

    ALLOWED_EXTENSIONS = {
        "screenshot": {"png", "jpg", "jpeg", "gif", "webp"},
        "video": {"mp4", "webm", "mov"},
        "log": {"log", "txt", "json", "har", "csv"},
        "attachment": {"pdf", "zip", "txt", "json", "csv", "md"},
    }

    # Security defaults
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # App metadata
    APP_NAME = "ReproCase"
    APP_TAGLINE = "Structured Bug Reproduction & Evidence Platform"


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}



def audit_environment_config(app_config: dict) -> list[str]:
    """Audit Flask config settings for unsafe production defaults."""
    warnings: list[str] = []
    if app_config.get("TESTING"):
        return warnings
    secret = str(app_config.get("SECRET_KEY") or "")
    if len(secret) < 16 or "change-in-production" in secret:
        warnings.append("SECRET_KEY should be replaced with a cryptographically strong value.")
    if app_config.get("DEBUG"):
        warnings.append("DEBUG must be disabled in production.")
    if not app_config.get("WTF_CSRF_ENABLED", True):
        warnings.append("WTF_CSRF_ENABLED should remain enabled.")
    return warnings


def is_production_hardened(app_config: dict) -> bool:
    """Return True when audit_environment_config emits zero warnings."""
    return len(audit_environment_config(app_config)) == 0

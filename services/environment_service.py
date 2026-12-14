from extensions import db
from models.environment import Environment
from services.bug_validation import calculate_confidence_score
from utils.validators import clean_text


def upsert_environment(bug, env_data: dict, commit: bool = True) -> Environment:
    """Create or update the primary environment profile for a bug report."""
    env = bug.primary_environment
    if env is None:
        env = Environment(bug_id=bug.id)
        db.session.add(env)

    env.browser = clean_text(env_data.get("browser"), 120)
    env.browser_version = clean_text(env_data.get("browser_version"), 60)
    env.os = clean_text(env_data.get("os"), 120)
    env.device = clean_text(env_data.get("device"), 120)
    env.app_version = clean_text(env_data.get("app_version"), 80)
    env.screen_resolution = clean_text(env_data.get("screen_resolution"), 60)
    env.network_condition = clean_text(env_data.get("network_condition"), 80)

    db.session.flush()
    db.session.expire(bug, ["environments"])
    calculate_confidence_score(bug)

    if commit:
        db.session.commit()
    return env


def has_complete_browser_os(env) -> bool:
    """Return True when environment record identifies both browser and OS."""
    if not env:
        return False
    return bool((env.browser or '').strip() and (env.os or '').strip())

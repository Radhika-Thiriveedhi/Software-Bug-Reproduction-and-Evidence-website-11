from sqlalchemy import or_
from extensions import db
from models.bug import Bug, BUG_STATUSES, PRIORITY_LEVELS, SEVERITY_LEVELS
from models.bug_history import BugHistory
from models.project import Project
from models.reproduction_step import ReproductionStep
from models.user import User
from services.bug_validation import calculate_confidence_score
from services.environment_service import upsert_environment
from services.notification_service import create_notification
from utils.date_helpers import utcnow
from utils.validators import clean_text


def generate_bug_code(project: Project) -> str:
    """Generate a human-readable key like EMP-101 for a bug within its project."""
    prefix = project.project_key or "RC"
    existing_count = Bug.query.filter_by(project_id=project.id).count()
    candidate_num = 101 + existing_count
    while Bug.query.filter_by(bug_code=f"{prefix}-{candidate_num}").first() is not None:
        candidate_num += 1
    return f"{prefix}-{candidate_num}"


def _refresh_bug_and_audit(
    bug: Bug,
    action_type: str,
    old_status: str,
    new_status: str,
    template: str,
    actor_id: int,
) -> None:
    db.session.flush()
    db.session.expire(bug, ["steps", "environments", "evidence_items"])
    calculate_confidence_score(bug)
    db.session.add(
        BugHistory(
            bug_id=bug.id,
            action_type=action_type,
            old_status=old_status,
            new_status=new_status,
            details=template.format(score=bug.confidence_score),
            changed_by=actor_id,
        )
    )


def create_bug_report(
    form_data: dict,
    reporter: User,
    steps_input: list[dict] | None = None,
) -> Bug:
    """Create a structured Bug with optional steps, environment profile, and history."""
    project_id = int(form_data["project_id"])
    project = db.session.get(Project, project_id)
    if not project:
        raise ValueError("Selected project does not exist.")

    severity = form_data.get("severity") or "Medium"
    if severity not in SEVERITY_LEVELS:
        severity = "Medium"

    priority = form_data.get("priority") or "P3 - Normal"
    if priority not in PRIORITY_LEVELS:
        priority = "P3 - Normal"

    assignee_id = form_data.get("assignee_id")
    assignee_id = int(assignee_id) if str(assignee_id or "").isdigit() else None

    bug = Bug(
        bug_code=generate_bug_code(project),
        project_id=project.id,
        title=clean_text(form_data.get("title"), 220),
        description=clean_text(form_data.get("description")),
        affected_module=clean_text(form_data.get("affected_module"), 120),
        preconditions=clean_text(form_data.get("preconditions")),
        expected_result=clean_text(form_data.get("expected_result")),
        actual_result=clean_text(form_data.get("actual_result")),
        severity=severity,
        priority=priority,
        status="Open",
        reporter_id=reporter.id,
        assignee_id=assignee_id,
    )
    db.session.add(bug)
    db.session.flush()

    # Create initial reproduction steps
    step_num = 1
    for item in steps_input or []:
        instruction = clean_text(item.get("instruction"))
        if not instruction:
            continue
        db.session.add(
            ReproductionStep(
                bug_id=bug.id,
                step_number=step_num,
                instruction=instruction,
                expected_result=clean_text(item.get("expected_result")),
                test_data=clean_text(item.get("test_data"), 255),
            )
        )
        step_num += 1

    # Save environment metadata if supplied
    env_fields = (
        "browser",
        "browser_version",
        "os",
        "device",
        "app_version",
        "screen_resolution",
        "network_condition",
    )
    if any(clean_text(form_data.get(field)) for field in env_fields):
        upsert_environment(bug, form_data, commit=False)

    _refresh_bug_and_audit(bug, 'created', '', 'Open', f'Reported {bug.display_key} with initial score {{score}}%.', reporter.id)

    if assignee_id and assignee_id != reporter.id:
        create_notification(
            user_id=assignee_id,
            bug_id=bug.id,
            category="assignment",
            message=f"{reporter.name} reported {bug.display_key} and assigned it to you.",
        )

    db.session.commit()
    return bug


def update_bug_report(bug: Bug, form_data: dict, actor: User) -> Bug:
    """Update structured bug details and environment profile, refreshing confidence score."""
    if form_data.get("project_id") and str(form_data.get("project_id")).isdigit():
        bug.project_id = int(form_data["project_id"])

    bug.title = clean_text(form_data.get("title"), 220) or bug.title
    bug.description = clean_text(form_data.get("description"))
    bug.affected_module = clean_text(form_data.get("affected_module"), 120)
    bug.preconditions = clean_text(form_data.get("preconditions"))
    bug.expected_result = clean_text(form_data.get("expected_result"))
    bug.actual_result = clean_text(form_data.get("actual_result"))

    if form_data.get("severity") in SEVERITY_LEVELS:
        bug.severity = form_data["severity"]
    if form_data.get("priority") in PRIORITY_LEVELS:
        bug.priority = form_data["priority"]
    if form_data.get("status") in BUG_STATUSES and actor.role in ("developer", "admin"):
        old = bug.status
        if old != form_data["status"]:
            bug.status = form_data["status"]
            db.session.add(
                BugHistory(
                    bug_id=bug.id,
                    action_type="status_change",
                    old_status=old,
                    new_status=bug.status,
                    details=f"Status updated from '{old}' to '{bug.status}' while editing report.",
                    changed_by=actor.id,
                )
            )

    upsert_environment(bug, form_data, commit=False)
    bug.updated_at = utcnow()
    _refresh_bug_and_audit(bug, 'edited', bug.status, bug.status, 'Updated bug details and environment profile (confidence {score}%).', actor.id)
    db.session.commit()
    return bug


def filter_bugs(filters: dict) -> list[Bug]:
    """Query bugs using search text, project, severity, status, assignee, and confidence."""
    query = Bug.query

    search = clean_text(filters.get("q"))
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Bug.title.ilike(pattern),
                Bug.bug_code.ilike(pattern),
                Bug.description.ilike(pattern),
                Bug.affected_module.ilike(pattern),
            )
        )

    if str(filters.get("project_id") or "").isdigit():
        query = query.filter(Bug.project_id == int(filters["project_id"]))

    severity = filters.get("severity")
    if severity in SEVERITY_LEVELS:
        query = query.filter(Bug.severity == severity)

    status = filters.get("status")
    if status in BUG_STATUSES:
        query = query.filter(Bug.status == status)

    assignee = filters.get("assignee_id")
    if assignee == "unassigned":
        query = query.filter(Bug.assignee_id.is_(None))
    elif str(assignee or "").isdigit():
        query = query.filter(Bug.assignee_id == int(assignee))

    if str(filters.get("reporter_id") or "").isdigit():
        query = query.filter(Bug.reporter_id == int(filters["reporter_id"]))

    min_conf = filters.get("min_confidence")
    if str(min_conf or "").isdigit():
        query = query.filter(Bug.confidence_score >= int(min_conf))

    sort_by = filters.get("sort", "updated")
    if sort_by == "confidence_desc":
        query = query.order_by(Bug.confidence_score.desc(), Bug.updated_at.desc())
    elif sort_by == "confidence_asc":
        query = query.order_by(Bug.confidence_score.asc(), Bug.updated_at.desc())
    elif sort_by == "newest":
        query = query.order_by(Bug.created_at.desc())
    else:
        query = query.order_by(Bug.updated_at.desc())

    return query.all()



def list_critical_unassigned_bugs(project_id: int | None = None, limit: int = 10) -> list[Bug]:
    """Return unassigned unresolved Critical/High defects ordered by highest clarity first."""
    capped = max(1, min(int(limit), 50))
    q = Bug.query.filter(
        Bug.assignee_id.is_(None),
        Bug.severity.in_(("Critical", "High")),
        Bug.status.notin_(("Fixed", "Closed")),
    )
    if project_id:
        q = q.filter_by(project_id=project_id)
    return q.order_by(Bug.confidence_score.desc(), Bug.id.asc()).limit(capped).all()



def compute_project_triage_ratio(bugs: list[Bug]) -> dict:
    """Return total, triage-ready (>=80 confidence), and readiness percentage for a project."""
    total = len(bugs)
    if total == 0:
        return {"total": 0, "triage_ready": 0, "ready_pct": 0.0}
    ready = sum(1 for b in bugs if b.confidence_score >= 80)
    return {"total": total, "triage_ready": ready, "ready_pct": round((ready / total) * 100.0, 1)}

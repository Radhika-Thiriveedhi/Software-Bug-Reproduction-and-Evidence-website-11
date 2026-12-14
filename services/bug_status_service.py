from extensions import db
from models.bug import BUG_STATUSES
from models.bug_history import BugHistory
from models.comment import Comment
from models.user import User
from services.notification_service import create_notification
from utils.date_helpers import utcnow
from utils.validators import clean_text


def record_history(
    bug,
    action_type: str,
    changed_by: int,
    old_status: str = "",
    new_status: str = "",
    details: str = "",
    commit: bool = False,
) -> BugHistory:
    """Append an entry to the bug's chronological audit timeline."""
    entry = BugHistory(
        bug_id=bug.id,
        action_type=action_type,
        old_status=old_status,
        new_status=new_status,
        details=clean_text(details),
        changed_by=changed_by,
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry


def change_bug_status(
    bug,
    new_status: str,
    actor: User,
    note: str = "",
) -> bool:
    """Transition bug status, record audit history, optional note, and notify stakeholders."""
    if new_status not in BUG_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'.")

    old_status = bug.status
    cleaned_note = clean_text(note)

    if old_status == new_status and not cleaned_note:
        return False

    bug.status = new_status
    bug.updated_at = utcnow()

    details = f"Status changed from '{old_status}' to '{new_status}'."
    if cleaned_note:
        details = f"{details} Note: {cleaned_note}"
        db.session.add(
            Comment(
                bug_id=bug.id,
                user_id=actor.id,
                comment=f"[{new_status}] {cleaned_note}",
                comment_type="status_note",
            )
        )

    record_history(
        bug=bug,
        action_type="status_change",
        changed_by=actor.id,
        old_status=old_status,
        new_status=new_status,
        details=details,
    )

    if bug.reporter_id and bug.reporter_id != actor.id:
        create_notification(
            user_id=bug.reporter_id,
            bug_id=bug.id,
            category="status",
            message=f"{actor.name} updated {bug.display_key} to '{new_status}'.",
        )
    if bug.assignee_id and bug.assignee_id not in (actor.id, bug.reporter_id):
        create_notification(
            user_id=bug.assignee_id,
            bug_id=bug.id,
            category="status",
            message=f"{actor.name} updated {bug.display_key} to '{new_status}'.",
        )

    db.session.commit()
    return True


def assign_bug(bug, assignee_id: int | None, actor: User, note: str = "") -> User | None:
    """Assign or unassign a bug to a developer/team member and notify them."""
    previous_name = bug.assignee.name if bug.assignee else "Unassigned"
    new_assignee = db.session.get(User, assignee_id) if assignee_id else None

    if assignee_id and not new_assignee:
        raise ValueError("Selected assignee was not found.")

    bug.assignee_id = new_assignee.id if new_assignee else None
    bug.updated_at = utcnow()

    new_name = new_assignee.name if new_assignee else "Unassigned"
    detail = f"Assigned from {previous_name} to {new_name}."
    if note:
        detail = f"{detail} {clean_text(note)}"

    record_history(
        bug=bug,
        action_type="assignment",
        changed_by=actor.id,
        old_status=bug.status,
        new_status=bug.status,
        details=detail,
    )

    if new_assignee and new_assignee.id != actor.id:
        create_notification(
            user_id=new_assignee.id,
            bug_id=bug.id,
            category="assignment",
            message=f"{actor.name} assigned {bug.display_key} ({bug.title[:55]}) to you.",
        )

    db.session.commit()
    return new_assignee


def is_resolved_status(status: str | None) -> bool:
    """Return True when bug status indicates resolution (Fixed or Closed)."""
    return (status or '').strip() in ('Fixed', 'Closed')



def summarize_bug_history(history_entries: list) -> dict:
    """Return event count and status transition count for a bug audit trail."""
    transitions = sum(1 for h in history_entries if h.action_type == "status_change")
    return {"total_events": len(history_entries), "status_transitions": transitions}

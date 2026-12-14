from extensions import db
from models.bug_history import BugHistory
from models.evidence import Evidence
from models.reproduction_step import ReproductionStep
from services.bug_validation import calculate_confidence_score
from utils.file_handler import (
    delete_uploaded_file,
    infer_evidence_type,
    save_uploaded_file,
)
from utils.validators import clean_text


def _record_evidence_event(bug, details: str, actor_id: int | None) -> None:
    db.session.flush()
    db.session.expire(bug, ["evidence_items"])
    calculate_confidence_score(bug)
    if actor_id:
        db.session.add(
            BugHistory(
                bug_id=bug.id,
                action_type="evidence_uploaded",
                old_status=bug.status,
                new_status=bug.status,
                details=details,
                changed_by=actor_id,
            )
        )
    db.session.commit()


def attach_evidence(
    bug,
    file_storage,
    uploaded_by: int,
    evidence_type: str = "screenshot",
    step_id: int | None = None,
    caption: str = "",
) -> Evidence:
    """Validate, store, and link diagnostic evidence to a bug or reproduction step."""
    resolved_type = infer_evidence_type(
        file_storage.filename if file_storage else "", evidence_type
    )

    step = None
    if step_id:
        step = db.session.get(ReproductionStep, int(step_id))
        if not step or step.bug_id != bug.id:
            raise ValueError("Selected reproduction step does not belong to this bug.")

    file_meta = save_uploaded_file(file_storage, resolved_type)

    evidence = Evidence(
        bug_id=bug.id,
        step_id=step.id if step else None,
        file_name=file_meta["file_name"],
        stored_name=file_meta["stored_name"],
        file_path=file_meta["file_path"],
        file_type=file_meta["file_type"],
        mime_type=file_meta["mime_type"],
        file_size=file_meta["file_size"],
        caption=clean_text(caption, 300),
        uploaded_by=uploaded_by,
    )
    db.session.add(evidence)
    scope_desc = f"step #{step.step_number}" if step else "overall report"
    _record_evidence_event(bug, f"Attached {file_meta['file_type']} '{file_meta['file_name']}' to {scope_desc}.", uploaded_by)
    return evidence


def remove_evidence(evidence: Evidence, actor_id: int | None = None) -> None:
    """Delete an evidence record and remove its stored file safely."""
    bug = evidence.bug
    file_name = evidence.file_name
    rel_path = evidence.file_path

    db.session.delete(evidence)
    _record_evidence_event(bug, f"Removed evidence '{file_name}'.", actor_id)
    delete_uploaded_file(rel_path)



def compute_bug_evidence_coverage(bug) -> dict:
    """Measure step-linked vs report-level evidence items and log presence for a bug."""
    items = list(bug.evidence_items or [])
    step_linked = sum(1 for ev in items if ev.step_id is not None)
    has_log = any(ev.file_type == "log" for ev in items)
    has_visual = any(ev.file_type in ("screenshot", "video") for ev in items)
    return {
        "total_items": len(items),
        "step_linked_items": step_linked,
        "has_log": has_log,
        "has_visual": has_visual,
    }



def compute_total_evidence_bytes(evidence_list: list) -> int:
    """Sum stored artifact sizes safely across evidence items."""
    return sum(max(0, int(getattr(ev, "file_size", 0) or 0)) for ev in evidence_list)

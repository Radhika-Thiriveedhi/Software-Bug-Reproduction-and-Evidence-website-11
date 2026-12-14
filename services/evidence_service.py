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
    db.session.flush()
    db.session.expire(bug, ["evidence_items"])
    calculate_confidence_score(bug)

    scope_desc = f"step #{step.step_number}" if step else "overall report"
    db.session.add(
        BugHistory(
            bug_id=bug.id,
            action_type="evidence_uploaded",
            old_status=bug.status,
            new_status=bug.status,
            details=f"Attached {file_meta['file_type']} '{file_meta['file_name']}' to {scope_desc}.",
            changed_by=uploaded_by,
        )
    )
    db.session.commit()
    return evidence


def remove_evidence(evidence: Evidence, actor_id: int | None = None) -> None:
    """Delete an evidence record and remove its stored file safely."""
    bug = evidence.bug
    file_name = evidence.file_name
    rel_path = evidence.file_path

    db.session.delete(evidence)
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
                details=f"Removed evidence '{file_name}'.",
                changed_by=actor_id,
            )
        )
    db.session.commit()
    delete_uploaded_file(rel_path)

from extensions import db
from models.bug_history import BugHistory
from models.reproduction_step import ReproductionStep
from services.bug_validation import calculate_confidence_score
from utils.validators import clean_text


def normalize_step_numbers(bug) -> None:
    """Ensure step numbers on a bug form a contiguous 1..N sequence."""
    ordered = (
        ReproductionStep.query.filter_by(bug_id=bug.id)
        .order_by(ReproductionStep.step_number.asc(), ReproductionStep.id.asc())
        .all()
    )
    for index, step in enumerate(ordered, start=1):
        step.step_number = index


def add_step(
    bug,
    instruction: str,
    expected_result: str = "",
    test_data: str = "",
    actor_id: int | None = None,
    position: int | None = None,
    commit: bool = True,
) -> ReproductionStep:
    """Append or insert a reproduction step and keep numbering consistent."""
    cleaned_instruction = clean_text(instruction)
    if not cleaned_instruction:
        raise ValueError("Step instruction cannot be empty.")

    existing = (
        ReproductionStep.query.filter_by(bug_id=bug.id)
        .order_by(ReproductionStep.step_number.asc(), ReproductionStep.id.asc())
        .all()
    )

    if position is not None and 1 <= position <= len(existing):
        for s in existing:
            if s.step_number >= position:
                s.step_number += 1
        target_number = position
    else:
        target_number = len(existing) + 1

    step = ReproductionStep(
        bug_id=bug.id,
        step_number=target_number,
        instruction=cleaned_instruction,
        expected_result=clean_text(expected_result),
        test_data=clean_text(test_data, 255),
    )
    db.session.add(step)
    db.session.flush()

    normalize_step_numbers(bug)
    db.session.expire(bug, ["steps"])
    calculate_confidence_score(bug)

    if actor_id:
        db.session.add(
            BugHistory(
                bug_id=bug.id,
                action_type="step_added",
                old_status=bug.status,
                new_status=bug.status,
                details=f"Added reproduction step #{step.step_number}: {cleaned_instruction[:90]}",
                changed_by=actor_id,
            )
        )

    if commit:
        db.session.commit()
    return step


def update_step(
    step: ReproductionStep,
    instruction: str,
    expected_result: str = "",
    test_data: str = "",
    actor_id: int | None = None,
    commit: bool = True,
) -> ReproductionStep:
    """Update a step's instruction, expected outcome, or sample data."""
    cleaned_instruction = clean_text(instruction)
    if not cleaned_instruction:
        raise ValueError("Step instruction cannot be empty.")

    step.instruction = cleaned_instruction
    step.expected_result = clean_text(expected_result)
    step.test_data = clean_text(test_data, 255)

    bug = step.bug
    db.session.flush()
    db.session.expire(bug, ["steps"])
    calculate_confidence_score(bug)

    if actor_id:
        db.session.add(
            BugHistory(
                bug_id=bug.id,
                action_type="step_updated",
                old_status=bug.status,
                new_status=bug.status,
                details=f"Updated reproduction step #{step.step_number}.",
                changed_by=actor_id,
            )
        )

    if commit:
        db.session.commit()
    return step


def delete_step(
    step: ReproductionStep, actor_id: int | None = None, commit: bool = True
) -> None:
    """Remove a reproduction step, detach any step-linked evidence safely, and renumber."""
    bug = step.bug
    removed_num = step.step_number

    for ev in list(step.evidence_items):
        ev.step_id = None

    db.session.delete(step)
    db.session.flush()
    normalize_step_numbers(bug)
    db.session.expire(bug, ["steps"])
    calculate_confidence_score(bug)

    if actor_id:
        db.session.add(
            BugHistory(
                bug_id=bug.id,
                action_type="step_updated",
                old_status=bug.status,
                new_status=bug.status,
                details=f"Removed reproduction step #{removed_num} and reordered sequence.",
                changed_by=actor_id,
            )
        )

    if commit:
        db.session.commit()


def move_step(
    step: ReproductionStep, direction: str, actor_id: int | None = None
) -> bool:
    """Swap a reproduction step up or down in the sequence."""
    ordered = (
        ReproductionStep.query.filter_by(bug_id=step.bug_id)
        .order_by(ReproductionStep.step_number.asc(), ReproductionStep.id.asc())
        .all()
    )
    index = next((i for i, item in enumerate(ordered) if item.id == step.id), None)
    if index is None:
        return False

    if direction == "up" and index > 0:
        swap_idx = index - 1
    elif direction == "down" and index < len(ordered) - 1:
        swap_idx = index + 1
    else:
        return False

    ordered[index], ordered[swap_idx] = ordered[swap_idx], ordered[index]
    for new_num, item in enumerate(ordered, start=1):
        item.step_number = new_num

    if actor_id:
        db.session.add(
            BugHistory(
                bug_id=step.bug_id,
                action_type="step_updated",
                old_status=step.bug.status,
                new_status=step.bug.status,
                details=f"Reordered reproduction steps ({direction}).",
                changed_by=actor_id,
            )
        )

    db.session.commit()
    return True

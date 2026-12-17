from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.bug import Bug
from models.comment import Comment
from models.reproduction_step import ReproductionStep
from services.bug_status_service import change_bug_status
from services.bug_validation import evaluate_bug_completeness
from services.reproduction_service import add_step, delete_step, move_step, update_step

reproduction_bp = Blueprint("reproduction", __name__)


@reproduction_bp.route("/bugs/<int:bug_id>/steps")
@login_required
def manage_steps(bug_id: int):
    """Manage, add, reorder, and audit reproduction steps for a bug."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)
    completeness = evaluate_bug_completeness(bug)
    return render_template(
        "reproduction/reproduction_steps.html",
        bug=bug,
        completeness=completeness,
    )


@reproduction_bp.route("/bugs/<int:bug_id>/steps/add", methods=["GET", "POST"])
@login_required
def add_step_view(bug_id: int):
    """Add a new reproduction step at the end or at a chosen position."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    if request.method == "POST":
        instruction = request.form.get("instruction", "")
        expected_result = request.form.get("expected_result", "")
        test_data = request.form.get("test_data", "")
        position_raw = request.form.get("position", "")
        position = int(position_raw) if position_raw.isdigit() else None

        try:
            step = add_step(
                bug=bug,
                instruction=instruction,
                expected_result=expected_result,
                test_data=test_data,
                actor_id=current_user.id,
                position=position,
            )
            flash(f"Added step #{step.step_number} to {bug.display_key}.", "success")
            return redirect(url_for("reproduction.manage_steps", bug_id=bug.id))
        except ValueError as exc:
            flash(str(exc), "error")
            return render_template("reproduction/add_step.html", bug=bug, form=request.form), 400

    return render_template("reproduction/add_step.html", bug=bug, form={})


@reproduction_bp.route("/steps/<int:step_id>/edit", methods=["GET", "POST"])
@login_required
def edit_step_view(step_id: int):
    """Edit an existing reproduction step."""
    step = db.session.get(ReproductionStep, step_id)
    if not step:
        abort(404)
    bug = step.bug

    if request.method == "POST":
        try:
            update_step(
                step=step,
                instruction=request.form.get("instruction", ""),
                expected_result=request.form.get("expected_result", ""),
                test_data=request.form.get("test_data", ""),
                actor_id=current_user.id,
            )
            flash(f"Step #{step.step_number} updated.", "success")
            return redirect(url_for("reproduction.manage_steps", bug_id=bug.id))
        except ValueError as exc:
            flash(str(exc), "error")
            return (
                render_template("reproduction/edit_step.html", bug=bug, step=step),
                400,
            )

    return render_template("reproduction/edit_step.html", bug=bug, step=step)


@reproduction_bp.route("/steps/<int:step_id>/delete", methods=["POST"])
@login_required
def delete_step_view(step_id: int):
    """Delete a reproduction step and normalize step numbering."""
    step = db.session.get(ReproductionStep, step_id)
    if not step:
        abort(404)
    bug_id = step.bug_id
    delete_step(step, actor_id=current_user.id)
    flash("Step removed and remaining steps renumbered.", "info")
    return redirect(url_for("reproduction.manage_steps", bug_id=bug_id))


@reproduction_bp.route("/steps/<int:step_id>/move/<direction>", methods=["POST"])
@login_required
def move_step_view(step_id: int, direction: str):
    """Move a step up or down in the reproduction sequence."""
    if direction not in ("up", "down"):
        abort(400)
    step = db.session.get(ReproductionStep, step_id)
    if not step:
        abort(404)
    moved = move_step(step, direction=direction, actor_id=current_user.id)
    if moved:
        flash(f"Step moved {direction}.", "success")
    return redirect(url_for("reproduction.manage_steps", bug_id=step.bug_id))


@reproduction_bp.route("/bugs/<int:bug_id>/checklist", methods=["GET", "POST"])
@login_required
def checklist(bug_id: int):
    """Interactive developer verification checklist walking through each step."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)
    completeness = evaluate_bug_completeness(bug)

    if request.method == "POST":
        if current_user.role not in ("developer", "admin"):
            abort(403)

        step_notes = []
        for step in bug.steps:
            outcome = request.form.get(f"step_status_{step.id}", "not_run")
            step_notes.append(f"Step {step.step_number}: {outcome.upper()}")

        target_status = request.form.get("target_status", "Confirmed")
        summary_note = (request.form.get("verification_note") or "").strip()
        env_tested = (request.form.get("env_tested") or "").strip()

        lines = ["Developer Reproduction Run:"]
        if env_tested:
            lines.append(f"Environment verified: {env_tested}")
        if step_notes:
            lines.append(" | ".join(step_notes))
        if summary_note:
            lines.append(summary_note)

        full_note = "\n".join(lines)

        if target_status in ("Confirmed", "In Progress", "Fixed", "Unable to Reproduce"):
            change_bug_status(bug, new_status=target_status, actor=current_user, note=full_note)
            flash(
                f"Reproduction run logged and {bug.display_key} moved to '{target_status}'.",
                "success",
            )
        else:
            db.session.add(
                Comment(
                    bug_id=bug.id,
                    user_id=current_user.id,
                    comment=full_note,
                    comment_type="reproduction_note",
                )
            )
            db.session.commit()
            flash("Reproduction run note saved.", "success")

        return redirect(url_for("bugs.bug_details", bug_id=bug.id))

    return render_template(
        "reproduction/reproduction_checklist.html",
        bug=bug,
        completeness=completeness,
    )



@reproduction_bp.route("/api/reproduction/stats")
@login_required
def api_reproduction_stats():
    """Return aggregate reproduction step coverage metrics across bugs."""
    total_bugs = Bug.query.count()
    total_steps = ReproductionStep.query.count()
    avg_steps = round(total_steps / total_bugs, 2) if total_bugs else 0.0
    return jsonify(
        {
            "total_bugs": total_bugs,
            "total_steps": total_steps,
            "avg_steps_per_bug": avg_steps,
        }
    )



@reproduction_bp.route("/api/bugs/<int:bug_id>/step-summary")
@login_required
def api_bug_step_summary(bug_id: int):
    """Expose per-bug step totals, test-data ratio, and sequence readiness boolean."""
    from services.reproduction_service import has_actionable_repro_sequence, summarize_bug_steps

    bug = db.session.get(Bug, bug_id)
    if not bug:
        return jsonify({"error": "Bug not found"}), 404
    info = summarize_bug_steps(bug)
    info["bug_id"] = bug.id
    info["actionable"] = has_actionable_repro_sequence(bug)
    return jsonify(info)

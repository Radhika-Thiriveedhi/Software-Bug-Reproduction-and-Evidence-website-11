from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.bug import BUG_STATUSES, PRIORITY_LEVELS, SEVERITY_LEVELS, Bug
from models.project import Project
from models.user import User
from services.bug_service import create_bug_report, filter_bugs, update_bug_report
from services.bug_status_service import assign_bug, change_bug_status
from services.bug_validation import evaluate_bug_completeness, validate_bug_submission
from services.duplicate_detection import find_similar_bugs
from utils.decorators import developer_or_admin_required

bug_bp = Blueprint("bugs", __name__)


def _render_edit_bug(bug, projects, status_code: int = 200):
    rendered = render_template(
        "bugs/edit_bug.html",
        bug=bug,
        projects=projects,
        severities=SEVERITY_LEVELS,
        priorities=PRIORITY_LEVELS,
        statuses=BUG_STATUSES,
    )
    return (rendered, status_code) if status_code != 200 else rendered


def _parse_steps_from_form(form) -> list[dict]:
    instructions = form.getlist("step_instruction[]")
    expected_results = form.getlist("step_expected[]")
    test_data_list = form.getlist("step_data[]")

    steps = []
    for idx, instr in enumerate(instructions):
        exp = expected_results[idx] if idx < len(expected_results) else ""
        data = test_data_list[idx] if idx < len(test_data_list) else ""
        if (instr or "").strip():
            steps.append(
                {
                    "instruction": instr,
                    "expected_result": exp,
                    "test_data": data,
                }
            )
    return steps


@bug_bp.route("/bugs")
@login_required
def list_bugs():
    """Search and filter bug reports across projects, severities, statuses, and clarity."""
    filters = {
        "q": request.args.get("q", ""),
        "project_id": request.args.get("project_id", ""),
        "severity": request.args.get("severity", ""),
        "status": request.args.get("status", ""),
        "assignee_id": request.args.get("assignee_id", ""),
        "min_confidence": request.args.get("min_confidence", ""),
        "sort": request.args.get("sort", "updated"),
    }
    bugs = filter_bugs(filters)
    projects = Project.query.order_by(Project.project_name.asc()).all()
    developers = User.query.filter(
        User.role.in_(["developer", "admin"]), User.is_active_account.is_(True)
    ).order_by(User.name.asc()).all()

    return render_template(
        "bugs/bugs.html",
        bugs=bugs,
        filters=filters,
        projects=projects,
        developers=developers,
        severities=SEVERITY_LEVELS,
        statuses=BUG_STATUSES,
    )


@bug_bp.route("/bugs/report", methods=["GET", "POST"])
@login_required
def report_bug():
    """Structured bug intake with duplicate detection, environment capture, and steps."""
    projects = Project.query.filter_by(status="Active").order_by(Project.project_name.asc()).all()
    developers = User.query.filter(
        User.role.in_(["developer", "admin"]), User.is_active_account.is_(True)
    ).order_by(User.name.asc()).all()

    if not projects:
        flash("Ask an administrator to create an active project before reporting bugs.", "warning")

    if request.method == "POST":
        steps_input = _parse_steps_from_form(request.form)
        validation = validate_bug_submission(request.form, steps_input)

        if not validation["valid"]:
            for err in validation["errors"]:
                flash(err, "error")
            return (
                render_template(
                    "bugs/report_bug.html",
                    projects=projects,
                    developers=developers,
                    severities=SEVERITY_LEVELS,
                    priorities=PRIORITY_LEVELS,
                    form=request.form,
                    steps_input=steps_input,
                ),
                400,
            )

        # Require confirmation if completeness warnings exist unless user clicks Save Anyway,
        # or create immediately while showing helpful completeness hints!
        bug = create_bug_report(request.form, reporter=current_user, steps_input=steps_input)
        for warn in validation["warnings"]:
            flash(warn, "warning")
        flash(
            f"Bug {bug.display_key} created (Reproduction completeness: {bug.confidence_score}%).",
            "success",
        )
        return redirect(url_for("bugs.bug_details", bug_id=bug.id))

    default_project_id = request.args.get("project_id", "")
    return render_template(
        "bugs/report_bug.html",
        projects=projects,
        developers=developers,
        severities=SEVERITY_LEVELS,
        priorities=PRIORITY_LEVELS,
        form={"project_id": default_project_id},
        steps_input=[],
    )


@bug_bp.route("/bugs/api/check-duplicates", methods=["GET", "POST"])
@login_required
def check_duplicates_api():
    """JSON endpoint returning potentially duplicate bugs based on title/description/module."""
    if request.method == "POST" and request.is_json:
        payload = request.get_json(silent=True) or {}
    else:
        payload = request.values

    title = payload.get("title", "")
    description = payload.get("description", "")
    affected_module = payload.get("affected_module", "")
    project_id = payload.get("project_id")
    exclude_id = payload.get("exclude_bug_id")

    matches = find_similar_bugs(
        title=title,
        description=description,
        affected_module=affected_module,
        project_id=int(project_id) if str(project_id or "").isdigit() else None,
        exclude_bug_id=int(exclude_id) if str(exclude_id or "").isdigit() else None,
    )
    for m in matches:
        m["url"] = url_for("bugs.bug_details", bug_id=m["id"])
    return jsonify({"matches": matches})


@bug_bp.route("/bugs/<int:bug_id>")
@login_required
def bug_details(bug_id: int):
    """Display structured bug dossier with steps, step-level evidence, environment, and timeline."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    completeness = evaluate_bug_completeness(bug)
    similar_bugs = find_similar_bugs(
        title=bug.title,
        description=bug.description,
        affected_module=bug.affected_module,
        project_id=bug.project_id,
        exclude_bug_id=bug.id,
        threshold=0.28,
        limit=3,
    )
    developers = User.query.filter(
        User.role.in_(["developer", "admin"]), User.is_active_account.is_(True)
    ).order_by(User.name.asc()).all()

    return render_template(
        "bugs/bug_details.html",
        bug=bug,
        completeness=completeness,
        similar_bugs=similar_bugs,
        developers=developers,
        statuses=BUG_STATUSES,
    )


@bug_bp.route("/bugs/<int:bug_id>/edit", methods=["GET", "POST"])
@login_required
def edit_bug(bug_id: int):
    """Edit bug details, expected/actual results, and environment profile."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    can_edit = (
        current_user.role == "admin"
        or current_user.id == bug.reporter_id
        or current_user.id == bug.assignee_id
        or current_user.role == "developer"
    )
    if not can_edit:
        abort(403)

    projects = Project.query.order_by(Project.project_name.asc()).all()

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        if len(title) < 6:
            flash("Bug title must be at least 6 characters.", "error")
            return _render_edit_bug(bug, projects, 400)

        update_bug_report(bug, request.form, actor=current_user)
        flash(
            f"{bug.display_key} updated. Reproduction completeness: {bug.confidence_score}%.",
            "success",
        )
        return redirect(url_for("bugs.bug_details", bug_id=bug.id))

    return _render_edit_bug(bug, projects)


@bug_bp.route("/bugs/<int:bug_id>/assign", methods=["GET", "POST"])
@developer_or_admin_required
def assign_bug_view(bug_id: int):
    """Assign a bug to a developer or reassign ownership."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    developers = User.query.filter(
        User.role.in_(["developer", "admin"]), User.is_active_account.is_(True)
    ).order_by(User.name.asc()).all()

    if request.method == "POST":
        raw_id = request.form.get("assignee_id", "")
        assignee_id = int(raw_id) if raw_id.isdigit() else None
        note = request.form.get("note", "")
        assignee = assign_bug(bug, assignee_id=assignee_id, actor=current_user, note=note)
        if assignee:
            flash(f"Assigned {bug.display_key} to {assignee.name}.", "success")
        else:
            flash(f"Unassigned {bug.display_key}.", "info")
        return redirect(url_for("bugs.bug_details", bug_id=bug.id))

    return render_template("bugs/assign_bug.html", bug=bug, developers=developers)


@bug_bp.route("/bugs/<int:bug_id>/status", methods=["POST"])
@login_required
def update_status(bug_id: int):
    """Update bug lifecycle status and record audit trail."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    new_status = request.form.get("status", "")
    note = request.form.get("note", "")

    # Developers & Admins can transition to any valid status;
    # Testers/Reporters can reopen or close their reported bugs.
    if current_user.role == "tester":
        if current_user.id != bug.reporter_id or new_status not in ("Reopened", "Closed"):
            abort(403)

    if new_status not in BUG_STATUSES:
        flash("Invalid bug status selected.", "error")
        return redirect(url_for("bugs.bug_details", bug_id=bug.id)), 400

    changed = change_bug_status(bug, new_status=new_status, actor=current_user, note=note)
    if changed:
        flash(f"{bug.display_key} status updated to '{new_status}'.", "success")
    else:
        flash("Status unchanged.", "info")
    return redirect(url_for("bugs.bug_details", bug_id=bug.id))


@bug_bp.route("/bugs/<int:bug_id>/timeline")
@login_required
def bug_timeline(bug_id: int):
    """View chronological audit history of status, assignment, step, and evidence events."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)
    return render_template("bugs/bug_timeline.html", bug=bug)



@bug_bp.route("/api/bugs/<int:bug_id>/dossier")
@login_required
def api_bug_dossier(bug_id: int):
    """Return structured JSON reproduction dossier including steps and completeness."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        return jsonify({"error": "Bug not found"}), 404
    comp = evaluate_bug_completeness(bug)
    return jsonify(
        {
            "id": bug.id,
            "bug_code": bug.display_key,
            "title": bug.title,
            "severity": bug.severity,
            "status": bug.status,
            "confidence_score": bug.confidence_score,
            "is_ready_for_triage": comp["is_ready_for_triage"],
            "missing_items": comp["missing_items"],
            "steps_count": len(bug.steps),
            "evidence_count": len(bug.evidence_items),
        }
    )



@bug_bp.route("/api/bugs/filter")
@login_required
def api_filter_bugs():
    """Return filtered bug tickets serialized cleanly for automation clients."""
    filters = {
        "q": request.args.get("q", ""),
        "project_id": request.args.get("project_id", ""),
        "severity": request.args.get("severity", ""),
        "status": request.args.get("status", ""),
        "assignee_id": request.args.get("assignee_id", ""),
        "min_confidence": request.args.get("min_confidence", ""),
        "sort": request.args.get("sort", "updated"),
    }
    bugs = filter_bugs(filters)
    return jsonify(
        {
            "count": len(bugs),
            "bugs": [
                {
                    "id": b.id,
                    "bug_code": b.display_key,
                    "title": b.title,
                    "severity": b.severity,
                    "status": b.status,
                    "confidence_score": b.confidence_score,
                }
                for b in bugs
            ],
        }
    )



@bug_bp.route("/api/bugs/<int:bug_id>/history")
@login_required
def api_bug_history(bug_id: int):
    """Return chronological audit timeline entries for bug_id as JSON."""
    from services.bug_status_service import summarize_bug_history

    bug = db.session.get(Bug, bug_id)
    if not bug:
        return jsonify({"error": "Bug not found"}), 404
    entries = list(bug.history_entries)
    return jsonify(
        {
            "bug_id": bug.id,
            "bug_code": bug.display_key,
            "summary": summarize_bug_history(entries),
            "events": [
                {
                    "id": h.id,
                    "action_type": h.action_type,
                    "old_status": h.old_status,
                    "new_status": h.new_status,
                    "details": h.details,
                }
                for h in entries[:25]
            ],
        }
    )

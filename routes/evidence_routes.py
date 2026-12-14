from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    jsonify,
    send_file,
    url_for,
)
from flask_login import current_user, login_required

from extensions import db
from models.bug import Bug
from models.evidence import EVIDENCE_TYPES, Evidence
from services.evidence_service import attach_evidence, remove_evidence
from utils.file_handler import read_log_preview, resolve_upload_path
from werkzeug.utils import secure_filename

evidence_bp = Blueprint("evidence", __name__)


@evidence_bp.route("/evidence")
@login_required
def list_evidence():
    """Browse all uploaded screenshots, videos, logs, and attachments."""
    file_type = request.args.get("type", "")
    bug_id = request.args.get("bug_id", "")

    query = Evidence.query
    if file_type in EVIDENCE_TYPES:
        query = query.filter_by(file_type=file_type)
    if bug_id.isdigit():
        query = query.filter_by(bug_id=int(bug_id))

    items = query.order_by(Evidence.uploaded_at.desc()).all()
    bugs = Bug.query.order_by(Bug.updated_at.desc()).all()

    return render_template(
        "evidence/evidence_list.html",
        items=items,
        bugs=bugs,
        selected_type=file_type,
        selected_bug_id=bug_id,
        evidence_types=EVIDENCE_TYPES,
    )


@evidence_bp.route("/bugs/<int:bug_id>/evidence/upload", methods=["GET", "POST"])
@login_required
def upload_evidence(bug_id: int):
    """Upload a screenshot, video, log file, or attachment linked to a bug or step."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    preselected_step_id = request.args.get("step_id", "")

    if request.method == "POST":
        evidence_type = request.form.get("file_type", "screenshot")
        step_id_raw = request.form.get("step_id", "")
        step_id = int(step_id_raw) if step_id_raw.isdigit() else None
        caption = request.form.get("caption", "")
        file_obj = request.files.get("evidence_file")

        try:
            evidence = attach_evidence(
                bug=bug,
                file_storage=file_obj,
                uploaded_by=current_user.id,
                evidence_type=evidence_type,
                step_id=step_id,
                caption=caption,
            )
            flash(
                f"Uploaded '{evidence.file_name}' ({evidence.file_type}). Completeness: {bug.confidence_score}%.",
                "success",
            )
            return redirect(url_for("evidence.evidence_details", evidence_id=evidence.id))
        except ValueError as exc:
            flash(str(exc), "error")
            return (
                render_template(
                    "evidence/upload_evidence.html",
                    bug=bug,
                    evidence_types=EVIDENCE_TYPES,
                    preselected_step_id=step_id_raw,
                ),
                400,
            )

    return render_template(
        "evidence/upload_evidence.html",
        bug=bug,
        evidence_types=EVIDENCE_TYPES,
        preselected_step_id=preselected_step_id,
    )


@evidence_bp.route("/evidence/<int:evidence_id>")
@login_required
def evidence_details(evidence_id: int):
    """Inspect evidence metadata with inline image, video, or formatted log viewer."""
    evidence = db.session.get(Evidence, evidence_id)
    if not evidence:
        abort(404)

    log_lines = read_log_preview(evidence.file_path)
    return render_template(
        "evidence/evidence_details.html",
        evidence=evidence,
        bug=evidence.bug,
        log_lines=log_lines,
    )


@evidence_bp.route("/evidence/<int:evidence_id>/file")
@login_required
def serve_evidence_file(evidence_id: int):
    """Serve stored evidence securely for inline preview or attachment download."""
    evidence = db.session.get(Evidence, evidence_id)
    if not evidence:
        abort(404)

    target = resolve_upload_path(evidence.file_path)
    if not target or not target.is_file():
        abort(404)

    as_download = request.args.get("download") == "1"
    resp = send_file(
        target,
        mimetype=evidence.mime_type,
        as_attachment=as_download,
        download_name=secure_filename(evidence.file_name) or evidence.stored_name,
    )
    resp.headers.setdefault("Content-Security-Policy", "sandbox")
    return resp


@evidence_bp.route("/evidence/<int:evidence_id>/delete", methods=["POST"])
@login_required
def delete_evidence_view(evidence_id: int):
    """Delete an uploaded evidence record (uploader, bug reporter, or admin)."""
    evidence = db.session.get(Evidence, evidence_id)
    if not evidence:
        abort(404)

    if current_user.role != "admin" and current_user.id not in (
        evidence.uploaded_by,
        evidence.bug.reporter_id,
    ):
        abort(403)

    bug_id = evidence.bug_id
    remove_evidence(evidence, actor_id=current_user.id)
    flash("Evidence item deleted.", "info")
    return redirect(url_for("bugs.bug_details", bug_id=bug_id))



@evidence_bp.route("/api/evidence/summary")
@login_required
def api_evidence_summary():
    """Return aggregate evidence file counts grouped by artifact category."""
    bug_id = request.args.get("bug_id", "")
    q = Evidence.query
    if bug_id.isdigit():
        q = q.filter_by(bug_id=int(bug_id))
    items = q.all()
    by_type = {t: 0 for t in EVIDENCE_TYPES}
    for item in items:
        by_type[item.file_type] = by_type.get(item.file_type, 0) + 1
    return jsonify({"total": len(items), "by_type": by_type})



@evidence_bp.route("/api/bugs/<int:bug_id>/evidence-coverage")
@login_required
def api_bug_evidence_coverage(bug_id: int):
    """Expose step-linked coverage, visual/log presence, and storage bytes for a bug."""
    from services.evidence_service import compute_bug_evidence_coverage, compute_total_evidence_bytes

    bug = db.session.get(Bug, bug_id)
    if not bug:
        return jsonify({"error": "Bug not found"}), 404
    cov = compute_bug_evidence_coverage(bug)
    cov["bug_id"] = bug.id
    cov["total_bytes"] = compute_total_evidence_bytes(bug.evidence_items)
    return jsonify(cov)

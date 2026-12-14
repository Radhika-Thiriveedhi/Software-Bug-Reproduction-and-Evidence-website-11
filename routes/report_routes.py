from pathlib import Path
from flask import Blueprint, current_app, flash, render_template, request, send_file
from flask_login import login_required

from models.project import Project
from services.report_service import build_analytics_summary, export_report_file

report_bp = Blueprint("reports", __name__)


@report_bp.route("/reports")
@login_required
def reports_home():
    """QA analytics dashboard with severity, status, and completeness metrics."""
    project_id_raw = request.args.get("project_id", "")
    project_id = int(project_id_raw) if project_id_raw.isdigit() else None
    summary = build_analytics_summary(project_id=project_id)
    projects = Project.query.order_by(Project.project_name.asc()).all()
    return render_template(
        "reports/reports.html",
        summary=summary,
        projects=projects,
        selected_project_id=project_id,
    )


@report_bp.route("/reports/summary")
@login_required
def bug_summary():
    """Printable structured bug summary and reproduction readiness table."""
    project_id_raw = request.args.get("project_id", "")
    project_id = int(project_id_raw) if project_id_raw.isdigit() else None
    summary = build_analytics_summary(project_id=project_id)
    projects = Project.query.order_by(Project.project_name.asc()).all()
    return render_template(
        "reports/bug_summary.html",
        summary=summary,
        projects=projects,
        selected_project_id=project_id,
    )


@report_bp.route("/reports/export", methods=["GET", "POST"])
@login_required
def export_report():
    """Generate downloadable CSV/JSON reports and show recently generated exports."""
    projects = Project.query.order_by(Project.project_name.asc()).all()
    export_dir = Path(current_app.config["EXPORT_FOLDER"]).resolve()
    export_dir.mkdir(parents=True, exist_ok=True)

    if request.method == "POST":
        fmt = request.form.get("format", "csv").lower()
        if fmt not in ("csv", "json"):
            fmt = "csv"
        project_id_raw = request.form.get("project_id", "")
        project_id = int(project_id_raw) if project_id_raw.isdigit() else None
        file_path, mimetype = export_report_file(fmt=fmt, project_id=project_id)
        return send_file(
            file_path,
            mimetype=mimetype,
            as_attachment=True,
            download_name=file_path.name,
        )

    existing_exports = sorted(
        [p for p in export_dir.iterdir() if p.is_file() and p.name != ".gitkeep"],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:10]

    return render_template(
        "reports/export_report.html",
        projects=projects,
        existing_exports=existing_exports,
    )


@report_bp.route("/reports/download/<fmt>")
@login_required
def quick_download(fmt: str):
    """One-click report download endpoint for CSV or JSON."""
    clean_fmt = "json" if fmt.lower() == "json" else "csv"
    project_id_raw = request.args.get("project_id", "")
    project_id = int(project_id_raw) if project_id_raw.isdigit() else None
    file_path, mimetype = export_report_file(fmt=clean_fmt, project_id=project_id)
    return send_file(
        file_path,
        mimetype=mimetype,
        as_attachment=True,
        download_name=file_path.name,
    )

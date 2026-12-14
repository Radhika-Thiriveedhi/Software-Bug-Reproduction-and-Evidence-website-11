from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required

from models.bug import Bug
from models.bug_history import BugHistory
from models.project import Project
from models.user import ROLE_ADMIN, ROLE_DEVELOPER, ROLE_TESTER, User
from services.report_service import build_analytics_summary

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    """Dispatch authenticated users to their role-tailored operational workspace."""
    summary = build_analytics_summary()
    recent_bugs = Bug.query.order_by(Bug.updated_at.desc()).limit(8).all()
    recent_activity = (
        BugHistory.query.order_by(BugHistory.changed_at.desc()).limit(10).all()
    )

    if current_user.role == ROLE_ADMIN:
        users_count = User.query.count()
        active_users = User.query.filter_by(is_active_account=True).count()
        unassigned_bugs = Bug.query.filter(
            Bug.assignee_id.is_(None), Bug.status.notin_(["Fixed", "Closed"])
        ).all()
        return render_template(
            "dashboard/admin_dashboard.html",
            summary=summary,
            recent_bugs=recent_bugs,
            recent_activity=recent_activity,
            users_count=users_count,
            active_users=active_users,
            unassigned_bugs=unassigned_bugs,
        )

    if current_user.role == ROLE_DEVELOPER:
        assigned_bugs = (
            Bug.query.filter_by(assignee_id=current_user.id)
            .order_by(Bug.updated_at.desc())
            .all()
        )
        open_assigned = [
            b
            for b in assigned_bugs
            if b.status in ("Open", "Confirmed", "In Progress", "Reopened")
        ]
        ready_queue = [b for b in open_assigned if b.confidence_score >= 70]
        needs_info = [
            b
            for b in open_assigned
            if b.confidence_score < 70 or b.status == "Unable to Reproduce"
        ]
        return render_template(
            "dashboard/developer_dashboard.html",
            summary=summary,
            assigned_bugs=assigned_bugs,
            open_assigned=open_assigned,
            ready_queue=ready_queue,
            needs_info=needs_info,
            recent_activity=recent_activity,
        )

    # Default: Tester / QA Engineer
    my_bugs = (
        Bug.query.filter_by(reporter_id=current_user.id)
        .order_by(Bug.updated_at.desc())
        .all()
    )
    needs_completion = [b for b in my_bugs if b.confidence_score < 75]
    unreproducible = [b for b in my_bugs if b.status == "Unable to Reproduce"]
    projects = Project.query.filter_by(status="Active").order_by(Project.project_name.asc()).all()
    return render_template(
        "dashboard/tester_dashboard.html",
        summary=summary,
        my_bugs=my_bugs,
        needs_completion=needs_completion,
        unreproducible=unreproducible,
        projects=projects,
        recent_bugs=recent_bugs,
    )


@dashboard_bp.route("/dashboard/overview")
@login_required
def overview():
    """Shared cross-team workspace overview showing live platform metrics."""
    summary = build_analytics_summary()
    recent_bugs = Bug.query.order_by(Bug.updated_at.desc()).limit(10).all()
    projects = Project.query.order_by(Project.project_name.asc()).all()
    return render_template(
        "dashboard/dashboard.html",
        summary=summary,
        recent_bugs=recent_bugs,
        projects=projects,
    )



@dashboard_bp.route("/health")
def health_check():
    """Lightweight liveness check reporting ReproCase database readiness."""
    return jsonify({"status": "ok", "app": "ReproCase", "bugs": Bug.query.count()})


@dashboard_bp.route("/api/summary")
@login_required
def api_workspace_summary():
    """Return authenticated JSON summary of defect clarity and active counts."""
    s = build_analytics_summary()
    return jsonify(
        {
            "total_bugs": s["total_bugs"],
            "open_active_count": s["open_active_count"],
            "fixed_count": s["fixed_count"],
            "unable_count": s["unable_count"],
            "avg_confidence": s["avg_confidence"],
            "total_steps": s["total_steps"],
            "total_evidence": s["total_evidence"],
        }
    )

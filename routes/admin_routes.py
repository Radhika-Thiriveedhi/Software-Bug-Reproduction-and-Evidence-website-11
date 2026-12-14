from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models.bug_history import BugHistory
from models.project import Project
from models.user import ROLE_LABELS, VALID_ROLES, User
from utils.decorators import admin_required
from utils.validators import clean_text, validate_email_address, validate_password

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/users", methods=["GET", "POST"])
@admin_required
def manage_users():
    """Admin console for managing team accounts, roles, and activation status."""
    if request.method == "POST":
        action = request.form.get("action", "update_role")

        if action == "create_user":
            name = clean_text(request.form.get("name"), 120)
            email_ok, email_or_err = validate_email_address(request.form.get("email", ""))
            password = request.form.get("password", "")
            role = request.form.get("role", "tester")
            job_title = clean_text(request.form.get("job_title"), 120)

            pw_ok, pw_err = validate_password(password)
            if len(name) < 2 or not email_ok or not pw_ok:
                flash("Provide a valid name, email, and password (min 6 chars).", "error")
                return redirect(url_for("admin.manage_users"))

            if role not in VALID_ROLES:
                role = "tester"

            if User.query.filter_by(email=email_or_err).first():
                flash("That email is already registered.", "error")
                return redirect(url_for("admin.manage_users"))

            user = User(
                name=name,
                email=email_or_err,
                role=role,
                job_title=job_title or ROLE_LABELS.get(role, ""),
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash(f"Created {user.role_label} account for {user.name}.", "success")
            return redirect(url_for("admin.manage_users"))

        target_id = request.form.get("user_id", "")
        target_user = db.session.get(User, int(target_id)) if target_id.isdigit() else None
        if not target_user:
            flash("User not found.", "error")
            return redirect(url_for("admin.manage_users"))

        if action == "toggle_active":
            if target_user.id == current_user.id:
                flash("You cannot deactivate your own active admin session.", "warning")
            else:
                target_user.is_active_account = not target_user.is_active_account
                db.session.commit()
                state = "activated" if target_user.is_active_account else "deactivated"
                flash(f"Account for {target_user.name} {state}.", "info")
        elif action == "update_role":
            new_role = request.form.get("role", "")
            if new_role in VALID_ROLES:
                if target_user.id == current_user.id and new_role != "admin":
                    flash("You cannot remove your own admin role.", "warning")
                else:
                    target_user.role = new_role
                    db.session.commit()
                    flash(f"Updated {target_user.name}'s role to {target_user.role_label}.", "success")

        return redirect(url_for("admin.manage_users"))

    users = User.query.order_by(User.created_at.desc()).all()
    return render_template(
        "admin/users.html",
        users=users,
        valid_roles=VALID_ROLES,
        role_labels=ROLE_LABELS,
    )


@admin_bp.route("/projects", methods=["GET", "POST"])
@admin_required
def manage_projects():
    """Admin overview of all projects with quick archive/reactivate controls."""
    if request.method == "POST":
        project_id = request.form.get("project_id", "")
        project = db.session.get(Project, int(project_id)) if project_id.isdigit() else None
        if project:
            project.status = "Archived" if project.status == "Active" else "Active"
            db.session.commit()
            flash(f"Project '{project.project_name}' marked as {project.status}.", "info")
        return redirect(url_for("admin.manage_projects"))

    projects = Project.query.order_by(Project.created_at.desc()).all()
    return render_template("admin/projects.html", projects=projects)


@admin_bp.route("/activity")
@admin_required
def activity_logs():
    """System-wide audit trail across all bug reports and team members."""
    action_filter = request.args.get("action_type", "")
    actor_filter = request.args.get("actor_id", "")

    query = BugHistory.query
    if action_filter:
        query = query.filter_by(action_type=action_filter)
    if actor_filter.isdigit():
        query = query.filter_by(changed_by=int(actor_filter))

    logs = query.order_by(BugHistory.changed_at.desc()).limit(150).all()
    users = User.query.order_by(User.name.asc()).all()
    action_types = [
        "created",
        "status_change",
        "assignment",
        "step_added",
        "step_updated",
        "evidence_uploaded",
        "comment_added",
        "edited",
    ]
    return render_template(
        "admin/activity_logs.html",
        logs=logs,
        users=users,
        action_types=action_types,
        selected_action=action_filter,
        selected_actor=actor_filter,
    )

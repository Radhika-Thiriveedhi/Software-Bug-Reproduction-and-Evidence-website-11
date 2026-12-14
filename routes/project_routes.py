from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.project import Project, ProjectMember
from models.user import User
from utils.decorators import admin_required
from utils.validators import clean_text, validate_project_key

project_bp = Blueprint("projects", __name__)


@project_bp.route("/projects")
@login_required
def list_projects():
    """List all software projects tracked in ReproCase."""
    show_archived = request.args.get("archived") == "1"
    query = Project.query
    if not show_archived:
        query = query.filter_by(status="Active")
    projects = query.order_by(Project.project_name.asc()).all()

    project_cards = []
    for project in projects:
        bugs = project.bugs.all()
        total = len(bugs)
        open_count = sum(
            1 for b in bugs if b.status in ("Open", "Confirmed", "In Progress", "Reopened")
        )
        avg_conf = round(sum(b.confidence_score for b in bugs) / total, 1) if total else 0
        project_cards.append(
            {
                "project": project,
                "total_bugs": total,
                "open_bugs": open_count,
                "avg_confidence": avg_conf,
            }
        )

    return render_template(
        "projects/projects.html",
        project_cards=project_cards,
        show_archived=show_archived,
    )


@project_bp.route("/projects/add", methods=["GET", "POST"])
@admin_required
def add_project():
    """Create a new tracked project and assign initial team members."""
    users = User.query.filter_by(is_active_account=True).order_by(User.name.asc()).all()

    if request.method == "POST":
        name = clean_text(request.form.get("project_name"), 150)
        key_input = request.form.get("project_key", "")
        description = clean_text(request.form.get("description"))
        repository_url = clean_text(request.form.get("repository_url"), 255)
        member_ids = [int(uid) for uid in request.form.getlist("member_ids") if uid.isdigit()]

        if len(name) < 2:
            flash("Project name must be at least 2 characters.", "error")
            return render_template("projects/add_project.html", users=users, form=request.form), 400

        if Project.query.filter_by(project_name=name).first():
            flash("A project with that name already exists.", "error")
            return render_template("projects/add_project.html", users=users, form=request.form), 409

        project_key = validate_project_key(key_input, fallback_name=name)
        if Project.query.filter_by(project_key=project_key).first():
            project_key = f"{project_key[:7]}{Project.query.count() + 1}"

        project = Project(
            project_name=name,
            project_key=project_key,
            description=description,
            repository_url=repository_url,
            created_by=current_user.id,
        )
        db.session.add(project)
        db.session.flush()

        for uid in set(member_ids):
            user = db.session.get(User, uid)
            if user:
                db.session.add(
                    ProjectMember(
                        project_id=project.id,
                        user_id=user.id,
                        assigned_role=user.role_label,
                    )
                )

        db.session.commit()
        flash(f"Project '{project.project_name}' ({project.project_key}) created.", "success")
        return redirect(url_for("projects.project_details", project_id=project.id))

    return render_template("projects/add_project.html", users=users, form={})


@project_bp.route("/projects/<int:project_id>")
@login_required
def project_details(project_id: int):
    """Show project overview, assigned testers/developers, and defect queue."""
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)

    bugs = project.bugs.all()
    total = len(bugs)
    open_count = sum(
        1 for b in bugs if b.status in ("Open", "Confirmed", "In Progress", "Reopened")
    )
    fixed_count = sum(1 for b in bugs if b.status in ("Fixed", "Closed"))
    avg_conf = round(sum(b.confidence_score for b in bugs) / total, 1) if total else 0

    all_users = User.query.filter_by(is_active_account=True).order_by(User.name.asc()).all()
    member_ids = {m.user_id for m in project.memberships}
    available_users = [u for u in all_users if u.id not in member_ids]

    return render_template(
        "projects/project_details.html",
        project=project,
        bugs=bugs,
        total_bugs=total,
        open_count=open_count,
        fixed_count=fixed_count,
        avg_confidence=avg_conf,
        available_users=available_users,
    )


@project_bp.route("/projects/<int:project_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_project(project_id: int):
    """Edit project metadata, status, and team memberships."""
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)

    users = User.query.filter_by(is_active_account=True).order_by(User.name.asc()).all()
    selected_ids = {m.user_id for m in project.memberships}

    if request.method == "POST":
        name = clean_text(request.form.get("project_name"), 150)
        description = clean_text(request.form.get("description"))
        repository_url = clean_text(request.form.get("repository_url"), 255)
        status = request.form.get("status", "Active")
        new_member_ids = {
            int(uid) for uid in request.form.getlist("member_ids") if uid.isdigit()
        }

        if len(name) < 2:
            flash("Project name must be at least 2 characters.", "error")
            return (
                render_template(
                    "projects/edit_project.html",
                    project=project,
                    users=users,
                    selected_ids=selected_ids,
                ),
                400,
            )

        existing = Project.query.filter(
            Project.project_name == name, Project.id != project.id
        ).first()
        if existing:
            flash("Another project already uses that name.", "error")
            return (
                render_template(
                    "projects/edit_project.html",
                    project=project,
                    users=users,
                    selected_ids=selected_ids,
                ),
                409,
            )

        project.project_name = name
        project.description = description
        project.repository_url = repository_url
        project.status = status if status in ("Active", "Archived") else "Active"

        # Synchronize memberships
        ProjectMember.query.filter_by(project_id=project.id).delete()
        for uid in new_member_ids:
            user = db.session.get(User, uid)
            if user:
                db.session.add(
                    ProjectMember(
                        project_id=project.id,
                        user_id=user.id,
                        assigned_role=user.role_label,
                    )
                )

        db.session.commit()
        flash("Project details updated.", "success")
        return redirect(url_for("projects.project_details", project_id=project.id))

    return render_template(
        "projects/edit_project.html",
        project=project,
        users=users,
        selected_ids=selected_ids,
    )


@project_bp.route("/projects/<int:project_id>/members", methods=["POST"])
@admin_required
def manage_member(project_id: int):
    """Quickly add or remove a tester/developer from a project."""
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)

    action = request.form.get("action", "add")
    user_id = request.form.get("user_id", "")
    if not user_id.isdigit():
        flash("Select a valid team member.", "error")
        return redirect(url_for("projects.project_details", project_id=project.id))

    uid = int(user_id)
    if action == "remove":
        ProjectMember.query.filter_by(project_id=project.id, user_id=uid).delete()
        db.session.commit()
        flash("Team member removed from project.", "info")
    else:
        user = db.session.get(User, uid)
        if user and not project.has_member(uid):
            db.session.add(
                ProjectMember(
                    project_id=project.id,
                    user_id=user.id,
                    assigned_role=user.role_label,
                )
            )
            db.session.commit()
            flash(f"Added {user.name} to {project.project_name}.", "success")

    return redirect(url_for("projects.project_details", project_id=project.id))

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models.bug import Bug
from models.project import Project
from models.user import ROLE_DEVELOPER, ROLE_TESTER, User
from services.notification_service import (
    mark_all_notifications_read,
    mark_notification_read,
)
from utils.helpers import is_safe_redirect_url
from utils.validators import clean_text, validate_email_address, validate_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    """Public landing page introducing ReproCase with a live sample defect dossier."""
    sample_bug = Bug.query.order_by(Bug.confidence_score.desc(), Bug.id.asc()).first()
    stats = {
        "total_bugs": Bug.query.count(),
        "total_projects": Project.query.count(),
        "high_clarity": Bug.query.filter(Bug.confidence_score >= 80).count(),
    }
    return render_template("index.html", sample_bug=sample_bug, stats=stats)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Sign in an existing user and redirect safely to their workspace."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        email_ok, email_or_err = validate_email_address(request.form.get("email", ""))
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        if not email_ok:
            flash(email_or_err, "error")
            return render_template("auth/login.html", email=request.form.get("email", "")), 400

        user = User.query.filter_by(email=email_or_err).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password. Please check your credentials.", "error")
            return render_template("auth/login.html", email=email_or_err), 401

        if not user.is_active_account:
            flash("This account has been deactivated by an administrator.", "error")
            return render_template("auth/login.html", email=email_or_err), 403

        login_user(user, remember=remember)
        flash(f"Welcome back, {user.name}.", "success")

        next_url = request.args.get("next") or request.form.get("next")
        if next_url and is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(url_for("dashboard.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new QA Tester or Developer account."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        name = clean_text(request.form.get("name"), 120)
        email_raw = request.form.get("email", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        role = request.form.get("role", ROLE_TESTER)
        job_title = clean_text(request.form.get("job_title"), 120)

        if len(name) < 2:
            flash("Full name must be at least 2 characters.", "error")
            return render_template("auth/register.html", form=request.form), 400

        email_ok, email_or_err = validate_email_address(email_raw)
        if not email_ok:
            flash(email_or_err, "error")
            return render_template("auth/register.html", form=request.form), 400

        pw_ok, pw_err = validate_password(password)
        if not pw_ok:
            flash(pw_err, "error")
            return render_template("auth/register.html", form=request.form), 400

        if password != confirm:
            flash("Password confirmation does not match.", "error")
            return render_template("auth/register.html", form=request.form), 400

        if role not in (ROLE_TESTER, ROLE_DEVELOPER):
            role = ROLE_TESTER

        if User.query.filter_by(email=email_or_err).first():
            flash("An account with that email already exists.", "error")
            return render_template("auth/register.html", form=request.form), 409

        user = User(
            name=name,
            email=email_or_err,
            role=role,
            job_title=job_title or ("QA Engineer" if role == ROLE_TESTER else "Software Developer"),
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created. Welcome to ReproCase.", "success")
        return redirect(url_for("dashboard.dashboard"))

    return render_template("auth/register.html", form={})


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    """End the authenticated session cleanly."""
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def read_notification(notification_id: int):
    mark_notification_read(notification_id, current_user.id)
    next_url = request.form.get("next") or request.referrer
    if next_url and is_safe_redirect_url(next_url):
        return redirect(next_url)
    return redirect(url_for("dashboard.dashboard"))


@auth_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def read_all_notifications():
    mark_all_notifications_read(current_user.id)
    flash("All notifications marked as read.", "info")
    next_url = request.referrer
    if next_url and is_safe_redirect_url(next_url):
        return redirect(next_url)
    return redirect(url_for("dashboard.dashboard"))



@auth_bp.route("/api/notifications/summary")
@login_required
def api_notifications_summary():
    """Return unread and total notification counts for the authenticated user."""
    unread = current_user.unread_notifications_count()
    total = current_user.notifications.count()
    return jsonify({"unread": unread, "total": total})

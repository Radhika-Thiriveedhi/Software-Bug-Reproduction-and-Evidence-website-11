from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.bug import Bug
from models.bug_history import BugHistory
from models.comment import COMMENT_TYPES, Comment
from services.notification_service import create_notification
from utils.date_helpers import utcnow
from utils.validators import clean_text

comment_bp = Blueprint("comments", __name__)


@comment_bp.route("/bugs/<int:bug_id>/comments", methods=["GET", "POST"])
@login_required
def bug_comments(bug_id: int):
    """View and post investigation comments or reproduction clarifications on a bug."""
    bug = db.session.get(Bug, bug_id)
    if not bug:
        abort(404)

    if request.method == "POST":
        body = clean_text(request.form.get("comment"))
        comment_type = request.form.get("comment_type", "investigation")
        if comment_type not in dict(COMMENT_TYPES):
            comment_type = "general"

        if len(body) < 2:
            flash("Comment cannot be empty.", "error")
            return (
                render_template(
                    "comments/comments.html",
                    bug=bug,
                    comment_types=COMMENT_TYPES,
                ),
                400,
            )

        comment = Comment(
            bug_id=bug.id,
            user_id=current_user.id,
            comment=body,
            comment_type=comment_type,
        )
        db.session.add(comment)
        bug.updated_at = utcnow()

        db.session.add(
            BugHistory(
                bug_id=bug.id,
                action_type="comment_added",
                old_status=bug.status,
                new_status=bug.status,
                details=f"{current_user.name} posted {dict(COMMENT_TYPES)[comment_type].lower()}: {body[:90]}",
                changed_by=current_user.id,
            )
        )

        # Notify reporter and assignee if different from commenter
        notified = {current_user.id}
        for target_id in (bug.reporter_id, bug.assignee_id):
            if target_id and target_id not in notified:
                create_notification(
                    user_id=target_id,
                    bug_id=bug.id,
                    category="comment",
                    message=f"{current_user.name} commented on {bug.display_key}: {body[:70]}",
                )
                notified.add(target_id)

        db.session.commit()
        flash("Comment added to bug thread.", "success")

        redirect_to = request.form.get("redirect_to")
        if redirect_to == "bug_details":
            return redirect(url_for("bugs.bug_details", bug_id=bug.id) + "#comments")
        return redirect(url_for("comments.bug_comments", bug_id=bug.id))

    return render_template(
        "comments/comments.html",
        bug=bug,
        comment_types=COMMENT_TYPES,
    )

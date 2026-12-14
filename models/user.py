from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager

ROLE_TESTER = "tester"
ROLE_DEVELOPER = "developer"
ROLE_ADMIN = "admin"

VALID_ROLES = (ROLE_TESTER, ROLE_DEVELOPER, ROLE_ADMIN)

ROLE_LABELS = {
    ROLE_TESTER: "Tester / QA Engineer",
    ROLE_DEVELOPER: "Developer",
    ROLE_ADMIN: "Administrator",
}


class User(UserMixin, db.Model):
    """Platform user account supporting Tester, Developer, and Admin roles."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False, default=ROLE_TESTER)
    job_title = db.Column(db.String(120), default="")
    is_active_account = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    created_projects = db.relationship(
        "Project", back_populates="creator", lazy="dynamic"
    )
    reported_bugs = db.relationship(
        "Bug",
        foreign_keys="Bug.reporter_id",
        back_populates="reporter",
        lazy="dynamic",
    )
    assigned_bugs = db.relationship(
        "Bug",
        foreign_keys="Bug.assignee_id",
        back_populates="assignee",
        lazy="dynamic",
    )
    comments = db.relationship("Comment", back_populates="author", lazy="dynamic")
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Notification.created_at.desc()",
        lazy="dynamic",
    )

    @property
    def is_active(self):
        return self.is_active_account

    @property
    def role_label(self):
        return ROLE_LABELS.get(self.role, self.role.title())

    @property
    def initials(self):
        parts = [part[0].upper() for part in self.name.split() if part]
        return "".join(parts[:2]) if parts else "U"

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles: str) -> bool:
        return self.role in roles

    def unread_notifications_count(self) -> int:
        return self.notifications.filter_by(is_read=False).count()

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str):
    if not user_id or not str(user_id).isdigit():
        return None
    return db.session.get(User, int(user_id))

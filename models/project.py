from datetime import datetime, timezone
from extensions import db


class Project(db.Model):
    """Software product or module tracked for bug reproduction."""

    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    project_name = db.Column(db.String(150), nullable=False, unique=True)
    project_key = db.Column(db.String(16), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False, default="")
    repository_url = db.Column(db.String(255), default="")
    status = db.Column(db.String(32), nullable=False, default="Active")
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    creator = db.relationship("User", back_populates="created_projects")
    memberships = db.relationship(
        "ProjectMember",
        back_populates="project",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    bugs = db.relationship(
        "Bug",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Bug.updated_at.desc()",
        lazy="dynamic",
    )

    @property
    def members(self):
        return [m.user for m in self.memberships if m.user is not None]

    def has_member(self, user_id: int) -> bool:
        return any(m.user_id == user_id for m in self.memberships)

    def open_bug_count(self) -> int:
        return self.bugs.filter(BugStatusFilter.is_active_expr()).count()

    def __repr__(self) -> str:
        return f"<Project {self.project_key}: {self.project_name}>"


class ProjectMember(db.Model):
    """Assignment link between a Project and a Tester or Developer."""

    __tablename__ = "project_members"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assigned_role = db.Column(db.String(64), default="")
    assigned_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.UniqueConstraint("project_id", "user_id", name="uq_project_member"),
    )

    project = db.relationship("Project", back_populates="memberships")
    user = db.relationship("User")

    def __repr__(self) -> str:
        return f"<ProjectMember project={self.project_id} user={self.user_id}>"


class BugStatusFilter:
    """Lazy helper to avoid circular imports when querying active bugs on Project."""

    @staticmethod
    def is_active_expr():
        from models.bug import Bug

        return Bug.status.notin_(["Fixed", "Closed"])

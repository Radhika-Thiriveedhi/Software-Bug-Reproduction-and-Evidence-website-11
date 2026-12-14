from datetime import datetime, timezone
from extensions import db

SEVERITY_LEVELS = ("Critical", "High", "Medium", "Low")
PRIORITY_LEVELS = ("P1 - Urgent", "P2 - High", "P3 - Normal", "P4 - Low")
BUG_STATUSES = (
    "Open",
    "Confirmed",
    "In Progress",
    "Fixed",
    "Unable to Reproduce",
    "Reopened",
    "Closed",
)


class Bug(db.Model):
    """Structured software defect report with reproduction data and confidence score."""

    __tablename__ = "bugs"

    id = db.Column(db.Integer, primary_key=True)
    bug_code = db.Column(db.String(32), unique=True, nullable=True, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    title = db.Column(db.String(220), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    affected_module = db.Column(db.String(120), nullable=False, default="")
    preconditions = db.Column(db.Text, nullable=False, default="")
    expected_result = db.Column(db.Text, nullable=False, default="")
    actual_result = db.Column(db.Text, nullable=False, default="")
    severity = db.Column(db.String(32), nullable=False, default="Medium")
    priority = db.Column(db.String(32), nullable=False, default="P3 - Normal")
    status = db.Column(db.String(40), nullable=False, default="Open")
    confidence_score = db.Column(db.Integer, nullable=False, default=0)

    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    project = db.relationship("Project", back_populates="bugs")
    reporter = db.relationship(
        "User", foreign_keys=[reporter_id], back_populates="reported_bugs"
    )
    assignee = db.relationship(
        "User", foreign_keys=[assignee_id], back_populates="assigned_bugs"
    )
    steps = db.relationship(
        "ReproductionStep",
        back_populates="bug",
        cascade="all, delete-orphan",
        order_by="ReproductionStep.step_number.asc()",
        lazy="selectin",
    )
    evidence_items = db.relationship(
        "Evidence",
        back_populates="bug",
        cascade="all, delete-orphan",
        order_by="Evidence.uploaded_at.desc()",
        lazy="selectin",
    )
    environments = db.relationship(
        "Environment",
        back_populates="bug",
        cascade="all, delete-orphan",
        order_by="Environment.recorded_at.desc()",
        lazy="selectin",
    )
    comments = db.relationship(
        "Comment",
        back_populates="bug",
        cascade="all, delete-orphan",
        order_by="Comment.created_at.asc()",
        lazy="selectin",
    )
    history_entries = db.relationship(
        "BugHistory",
        back_populates="bug",
        cascade="all, delete-orphan",
        order_by="BugHistory.changed_at.desc()",
        lazy="selectin",
    )

    @property
    def primary_environment(self):
        return self.environments[0] if self.environments else None

    @property
    def display_key(self) -> str:
        return self.bug_code or f"BUG-{self.id}"

    @property
    def bug_level_evidence(self):
        return [item for item in self.evidence_items if item.step_id is None]

    def __repr__(self) -> str:
        return f"<Bug {self.display_key}: {self.title[:40]}>"

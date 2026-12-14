from datetime import datetime, timezone
from extensions import db


class BugHistory(db.Model):
    """Audit trail recording status transitions, assignments, edits, and evidence uploads."""

    __tablename__ = "bug_history"

    id = db.Column(db.Integer, primary_key=True)
    bug_id = db.Column(db.Integer, db.ForeignKey("bugs.id"), nullable=False, index=True)
    action_type = db.Column(db.String(40), nullable=False, default="status_change")
    old_status = db.Column(db.String(80), nullable=False, default="")
    new_status = db.Column(db.String(80), nullable=False, default="")
    details = db.Column(db.Text, nullable=False, default="")
    changed_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    changed_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    bug = db.relationship("Bug", back_populates="history_entries")
    actor = db.relationship("User")

    def __repr__(self) -> str:
        return f"<BugHistory bug={self.bug_id} {self.action_type}: {self.old_status}->{self.new_status}>"

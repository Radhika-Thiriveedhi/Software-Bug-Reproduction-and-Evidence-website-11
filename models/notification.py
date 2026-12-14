from datetime import datetime, timezone
from extensions import db


class Notification(db.Model):
    """In-app notification for assignments, status updates, comments, and mentions."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    bug_id = db.Column(db.Integer, db.ForeignKey("bugs.id"), nullable=True)
    message = db.Column(db.String(320), nullable=False)
    category = db.Column(db.String(40), nullable=False, default="info")
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship("User", back_populates="notifications")
    bug = db.relationship("Bug")

    def __repr__(self) -> str:
        return f"<Notification user={self.user_id} read={self.is_read}>"

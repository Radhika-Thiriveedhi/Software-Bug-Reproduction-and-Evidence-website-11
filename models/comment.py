from datetime import datetime, timezone
from extensions import db

COMMENT_TYPES = (
    ("investigation", "Investigation Note"),
    ("reproduction_note", "Reproduction Note"),
    ("status_note", "Status Justification"),
    ("general", "Discussion"),
)


class Comment(db.Model):
    """Investigation notes, clarification questions, and developer comments on a bug."""

    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    bug_id = db.Column(db.Integer, db.ForeignKey("bugs.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    comment_type = db.Column(db.String(32), nullable=False, default="investigation")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    bug = db.relationship("Bug", back_populates="comments")
    author = db.relationship("User", back_populates="comments")

    @property
    def type_label(self) -> str:
        return dict(COMMENT_TYPES).get(self.comment_type, "Discussion")

    def __repr__(self) -> str:
        return f"<Comment {self.id} bug={self.bug_id}>"

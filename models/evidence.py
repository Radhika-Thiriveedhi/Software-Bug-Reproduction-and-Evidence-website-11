from datetime import datetime, timezone
from extensions import db

EVIDENCE_TYPES = ("screenshot", "video", "log", "attachment")


class Evidence(db.Model):
    """Uploaded diagnostic artifact attached to a bug or a specific reproduction step."""

    __tablename__ = "evidence"

    id = db.Column(db.Integer, primary_key=True)
    bug_id = db.Column(db.Integer, db.ForeignKey("bugs.id"), nullable=False, index=True)
    step_id = db.Column(
        db.Integer, db.ForeignKey("reproduction_steps.id"), nullable=True, index=True
    )
    file_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(32), nullable=False, default="attachment")
    mime_type = db.Column(db.String(120), nullable=False, default="application/octet-stream")
    file_size = db.Column(db.Integer, nullable=False, default=0)
    caption = db.Column(db.String(300), nullable=False, default="")
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    uploaded_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    bug = db.relationship("Bug", back_populates="evidence_items")
    step = db.relationship("ReproductionStep", back_populates="evidence_items")
    uploader = db.relationship("User")

    @property
    def human_size(self) -> str:
        size = float(self.file_size or 0)
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024.0:
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

    def __repr__(self) -> str:
        return f"<Evidence {self.id}: {self.file_name} ({self.file_type})>"

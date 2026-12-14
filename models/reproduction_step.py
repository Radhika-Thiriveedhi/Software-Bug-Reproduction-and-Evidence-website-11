from datetime import datetime, timezone
from extensions import db


class ReproductionStep(db.Model):
    """Ordered action step to reproduce a software bug."""

    __tablename__ = "reproduction_steps"

    id = db.Column(db.Integer, primary_key=True)
    bug_id = db.Column(db.Integer, db.ForeignKey("bugs.id"), nullable=False, index=True)
    step_number = db.Column(db.Integer, nullable=False, default=1)
    instruction = db.Column(db.Text, nullable=False)
    expected_result = db.Column(db.Text, nullable=False, default="")
    test_data = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    bug = db.relationship("Bug", back_populates="steps")
    evidence_items = db.relationship(
        "Evidence",
        back_populates="step",
        order_by="Evidence.uploaded_at.desc()",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<ReproductionStep bug={self.bug_id} #{self.step_number}>"

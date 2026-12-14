from datetime import datetime, timezone
from extensions import db


class Environment(db.Model):
    """System, browser, device, and build metadata where a bug occurred."""

    __tablename__ = "environments"

    id = db.Column(db.Integer, primary_key=True)
    bug_id = db.Column(db.Integer, db.ForeignKey("bugs.id"), nullable=False, index=True)
    browser = db.Column(db.String(120), nullable=False, default="")
    browser_version = db.Column(db.String(60), nullable=False, default="")
    os = db.Column(db.String(120), nullable=False, default="")
    device = db.Column(db.String(120), nullable=False, default="")
    app_version = db.Column(db.String(80), nullable=False, default="")
    screen_resolution = db.Column(db.String(60), nullable=False, default="")
    network_condition = db.Column(db.String(80), nullable=False, default="")
    recorded_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    bug = db.relationship("Bug", back_populates="environments")

    @property
    def summary(self) -> str:
        parts = [
            p
            for p in (
                f"{self.browser} {self.browser_version}".strip(),
                self.os,
                self.device,
                f"v{self.app_version}" if self.app_version and not self.app_version.startswith("v") else self.app_version,
            )
            if p
        ]
        return " · ".join(parts) if parts else "Environment not specified"

    def __repr__(self) -> str:
        return f"<Environment bug={self.bug_id}: {self.browser} on {self.os}>"

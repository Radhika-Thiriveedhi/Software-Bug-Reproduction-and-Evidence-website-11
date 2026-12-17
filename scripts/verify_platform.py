"""Isolated runtime smoke verification for ReproCase database seed and health checks."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import (
    _ensure_runtime_directories,
    create_app,
    is_seed_populated,
    seed_sample_data,
    summarize_workspace_counts,
)
from extensions import db


def run_smoke_verification() -> dict[str, int]:
    """Boot testing app in a temp folder, seed demo records, probe /health, and return counts."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        app = create_app(config_name="testing", seed_demo=False)
        app.config.update(
            UPLOAD_FOLDER=tmp_path / "uploads",
            EXPORT_FOLDER=tmp_path / "exports",
            INSTANCE_DIR=tmp_path / "instance",
        )
        _ensure_runtime_directories(app)
        with app.app_context():
            seed_sample_data(app)
            assert is_seed_populated() is True
            counts = summarize_workspace_counts()
            assert counts["users"] >= 3 and counts["projects"] >= 2 and counts["bugs"] >= 3
            client = app.test_client()
            assert client.get("/health").status_code == 200
            res_env = client.get("/api/projects/1/environments")
            assert res_env.status_code in (200, 302)
            db.session.remove()
            db.drop_all()
            return counts


if __name__ == "__main__":
    res = run_smoke_verification()
    print(f"ReproCase smoke verification passed: {res}")

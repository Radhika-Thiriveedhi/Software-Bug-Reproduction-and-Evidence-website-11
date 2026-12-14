import mimetypes
import uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename

TYPE_SUBDIRS = {
    "screenshot": "screenshots",
    "video": "videos",
    "log": "logs",
    "attachment": "attachments",
}

TEXT_LOG_EXTENSIONS = {".log", ".txt", ".json", ".csv", ".har", ".md"}


def allowed_file(filename: str, evidence_type: str) -> bool:
    """Verify that the uploaded filename has an allowed extension for the evidence type."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    allowed = current_app.config["ALLOWED_EXTENSIONS"].get(evidence_type, set())
    return ext in allowed


def infer_evidence_type(filename: str, requested_type: str | None = None) -> str:
    """Validate requested evidence type or infer a matching category from extension."""
    if requested_type in TYPE_SUBDIRS and allowed_file(filename, requested_type):
        return requested_type
    if "." in (filename or ""):
        ext = filename.rsplit(".", 1)[1].lower()
        for ev_type, exts in current_app.config["ALLOWED_EXTENSIONS"].items():
            if ext in exts:
                return ev_type
    return requested_type if requested_type in TYPE_SUBDIRS else "attachment"


def save_uploaded_file(file_storage, evidence_type: str) -> dict:
    """Validate and save an uploaded file safely inside the configured upload folder."""
    if not file_storage or not file_storage.filename:
        raise ValueError("Please select a file to upload.")

    original_name = Path(file_storage.filename).name
    safe_name = secure_filename(original_name)
    if not safe_name:
        raise ValueError("Invalid filename supplied.")

    if evidence_type not in TYPE_SUBDIRS:
        raise ValueError("Unsupported evidence type.")

    if not allowed_file(original_name, evidence_type):
        allowed = ", ".join(
            sorted(current_app.config["ALLOWED_EXTENSIONS"].get(evidence_type, set()))
        )
        raise ValueError(
            f"File extension not permitted for {evidence_type}. Allowed: {allowed}."
        )

    subdir = TYPE_SUBDIRS[evidence_type]
    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    target_dir = (upload_root / subdir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
    target_path = (target_dir / stored_name).resolve()

    if upload_root not in target_path.parents:
        raise ValueError("Resolved upload path escapes upload directory.")

    file_storage.save(str(target_path))
    file_size = target_path.stat().st_size
    if file_size == 0:
        target_path.unlink(missing_ok=True)
        raise ValueError("Uploaded file is empty.")

    mime_type = (
        file_storage.mimetype
        or mimetypes.guess_type(original_name)[0]
        or "application/octet-stream"
    )
    rel_path = f"{subdir}/{stored_name}"

    return {
        "file_name": original_name,
        "stored_name": stored_name,
        "file_path": rel_path,
        "file_size": file_size,
        "mime_type": mime_type,
        "file_type": evidence_type,
    }


def resolve_upload_path(rel_path: str) -> Path | None:
    """Resolve a stored relative path safely inside UPLOAD_FOLDER."""
    if not rel_path:
        return None
    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    candidate = (upload_root / rel_path).resolve()
    if upload_root not in candidate.parents:
        return None
    return candidate


def delete_uploaded_file(rel_path: str) -> bool:
    """Delete a stored upload file safely if it exists."""
    target = resolve_upload_path(rel_path)
    if target and target.is_file():
        target.unlink(missing_ok=True)
        return True
    return False


def read_log_preview(rel_path: str, max_lines: int = 250) -> list[dict] | None:
    """Read text-based log/attachment contents as numbered lines for inline inspection."""
    target = resolve_upload_path(rel_path)
    if not target or not target.is_file():
        return None
    if target.suffix.lower() not in TEXT_LOG_EXTENSIONS:
        return None

    lines = []
    try:
        content = target.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

    for idx, line in enumerate(content.splitlines()[:max_lines], start=1):
        lower = line.lower()
        level = "normal"
        if any(token in lower for token in ("error", "exception", "traceback", "fatal", "500")):
            level = "error"
        elif any(token in lower for token in ("warn", "timeout", "deprecated", "404", "403")):
            level = "warn"
        lines.append({"number": idx, "text": line, "level": level})
    return lines

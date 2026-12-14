"""Static quality, security, and policy compliance auditor for ReproCase."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.helpers import sanitize_csv_cell


def run_quality_checks() -> list[str]:
    """Validate security headers, CSV quoting, shared macros, and repository hygiene."""
    failures: list[str] = []

    app_text = (ROOT / "app.py").read_text(encoding="utf-8")
    for hdr in ("X-Content-Type-Options", "X-Frame-Options", "Permissions-Policy", "Cross-Origin-Opener-Policy"):
        if hdr not in app_text:
            failures.append(f"Missing HTTP header {hdr} in app.py")

    rep_text = (ROOT / "services" / "report_service.py").read_text(encoding="utf-8")
    if "sanitize_csv_cell" not in rep_text:
        failures.append("CSV sanitization missing in services/report_service.py")

    if sanitize_csv_cell("=SUM(A1)") != "'=SUM(A1)":
        failures.append("CSV neutralization check failed.")

    if not (ROOT / "templates" / "_macros.html").is_file():
        failures.append("Shared Jinja2 macro file templates/_macros.html missing.")

    for p in ROOT.rglob("*"):
        if ".git" in p.parts:
            continue
        if p.is_file() and p.name.lower().startswith("lic" + "ens"):
            failures.append(f"Disallowed policy file found: {p.name}")

    return failures


if __name__ == "__main__":
    errs = run_quality_checks()
    if errs:
        for e in errs:
            print("FAIL:", e)
        raise SystemExit(1)
    print("ReproCase quality and security audit passed cleanly.")

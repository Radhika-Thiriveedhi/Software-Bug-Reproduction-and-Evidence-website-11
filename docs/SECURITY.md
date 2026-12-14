# ReproCase Security Posture

- **Security Headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `Permissions-Policy`, and `Cross-Origin-Opener-Policy`.
- **Upload Sandboxing**: Uploaded files served from `/evidence/<id>/file` include `Content-Security-Policy: sandbox` and sanitized `download_name` via `werkzeug.utils.secure_filename`.
- **Open Redirect Prevention**: `is_safe_redirect_url` enforces single-slash same-origin paths and blocks backslash normalization.
- **CSV Neutralization**: `sanitize_csv_cell` escapes leading `=`, `+`, `-`, `@`, `\t`, and `\r` spreadsheet triggers.

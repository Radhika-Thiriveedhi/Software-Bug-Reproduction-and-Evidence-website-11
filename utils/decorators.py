from functools import wraps
from flask import abort, jsonify, request
from flask_login import current_user, login_required


def role_required(*roles: str):
    """Restrict route access to authenticated users holding one of the allowed roles."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                if request.is_json or request.path.startswith("/api/"):
                    return jsonify({"error": "Permission denied for this role."}), 403
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def admin_required(view_func):
    return role_required("admin")(view_func)


def tester_or_admin_required(view_func):
    return role_required("tester", "admin")(view_func)


def developer_or_admin_required(view_func):
    return role_required("developer", "admin")(view_func)

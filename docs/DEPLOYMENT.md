# Deployment Checklist

1. Configure a unique `SECRET_KEY` (`>= 32` characters) and set `FLASK_ENV=production`.
2. Ensure `WTF_CSRF_ENABLED=True` and HTTPS session cookies remain enabled.
3. Run `python scripts/check_quality.py` and `pytest -v` in CI before rollout.

4. Confirm `exports/` and `uploads/` sit on persistent storage with read/write permissions.

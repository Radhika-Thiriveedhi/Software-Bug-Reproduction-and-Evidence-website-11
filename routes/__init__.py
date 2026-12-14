from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.bug_routes import bug_bp
from routes.comment_routes import comment_bp
from routes.dashboard_routes import dashboard_bp
from routes.evidence_routes import evidence_bp
from routes.project_routes import project_bp
from routes.report_routes import report_bp
from routes.reproduction_routes import reproduction_bp


def register_blueprints(app) -> None:
    """Attach all ReproCase blueprints to the Flask application."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(project_bp)
    app.register_blueprint(bug_bp)
    app.register_blueprint(reproduction_bp)
    app.register_blueprint(evidence_bp)
    app.register_blueprint(comment_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(admin_bp)

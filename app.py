import os
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw
from flask import Flask, render_template

from config import CONFIG_MAP
from extensions import csrf, db, login_manager
from routes import register_blueprints
from utils.date_helpers import format_datetime, time_ago
from utils.helpers import confidence_tier, severity_badge_class, status_badge_class


def create_app(config_name: str | None = None, seed_demo: bool = True) -> Flask:
    """Application factory creating and configuring the ReproCase Flask app."""
    env_name = config_name or os.environ.get("FLASK_ENV", "development")
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)

    _ensure_runtime_directories(app)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    register_blueprints(app)
    _register_error_handlers(app)
    _register_template_helpers(app)
    _register_security_headers(app)

    with app.app_context():
        db.create_all()
        if seed_demo and not app.config.get("TESTING", False):
            seed_sample_data(app)

    return app


def _ensure_runtime_directories(app: Flask) -> None:
    Path(app.config["INSTANCE_DIR"]).mkdir(parents=True, exist_ok=True)
    upload_root = Path(app.config["UPLOAD_FOLDER"])
    for sub in ("screenshots", "videos", "logs", "attachments"):
        (upload_root / sub).mkdir(parents=True, exist_ok=True)
    Path(app.config["EXPORT_FOLDER"]).mkdir(parents=True, exist_ok=True)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def _register_template_helpers(app: Flask) -> None:
    @app.context_processor
    def inject_helpers():
        from flask_login import current_user

        unread_items = []
        unread_count = 0
        if current_user.is_authenticated:
            unread_items = current_user.notifications.filter_by(is_read=False).limit(6).all()
            unread_count = current_user.unread_notifications_count()

        return {
            "format_datetime": format_datetime,
            "time_ago": time_ago,
            "confidence_tier": confidence_tier,
            "severity_badge_class": severity_badge_class,
            "status_badge_class": status_badge_class,
            "unread_notifications": unread_items,
            "unread_notifications_count": unread_count,
            "current_year": datetime.now(timezone.utc).year,
        }


def _register_security_headers(app: Flask) -> None:
    @app.after_request
    def apply_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        return response


def _create_seed_artifacts(app: Flask) -> dict[str, dict]:
    """Generate real local sample screenshot and log files for demo evidence inspection."""
    upload_root = Path(app.config["UPLOAD_FOLDER"])
    screenshot_rel = "screenshots/demo_login_button_freeze.png"
    screenshot_path = upload_root / screenshot_rel

    if not screenshot_path.exists():
        img = Image.new("RGB", (880, 480), color=(246, 243, 236))
        draw = ImageDraw.Draw(img)
        draw.rectangle([40, 36, 840, 96], fill=(30, 28, 25))
        draw.text((64, 58), "Employee Portal  |  Sign In  (Simulated Capture)", fill=(246, 243, 236))
        draw.rectangle([220, 140, 660, 410], fill=(255, 254, 250), outline=(210, 204, 192), width=2)
        draw.text((255, 168), "Username: ananya.qa@company.local", fill=(30, 28, 25))
        draw.rectangle([255, 198, 625, 234], fill=(239, 234, 224), outline=(190, 184, 174))
        draw.text((255, 252), "Password: ••••••••••••", fill=(30, 28, 25))
        draw.rectangle([255, 282, 625, 318], fill=(239, 234, 224), outline=(190, 184, 174))
        draw.rectangle([255, 342, 435, 386], fill=(184, 74, 46))
        draw.text((290, 357), "Sign In (Disabled?)", fill=(255, 254, 250))
        draw.text((255, 426), "Console: Uncaught TypeError in authHandler.js:142", fill=(158, 42, 43))
        img.save(screenshot_path)

    log_rel = "logs/demo_console_login_error.log"
    log_path = upload_root / log_rel
    if not log_path.exists():
        log_content = "\n".join(
            [
                "2026-12-14T09:14:02.114Z INFO  [Router] Navigated to /portal/login",
                "2026-12-14T09:14:05.388Z INFO  [AuthForm] Input validated for user ananya.qa",
                "2026-12-14T09:14:06.012Z WARN  [Session] CSRF meta tag missing on legacy layout",
                "2026-12-14T09:14:07.441Z ERROR [authHandler.js:142] Uncaught TypeError: Cannot read properties of null (reading 'value')",
                "    at submitCredentials (https://portal.internal/assets/authHandler.js:142:29)",
                "    at HTMLButtonElement.<anonymous> (https://portal.internal/assets/authHandler.js:88:13)",
                "2026-12-14T09:14:07.445Z WARN  [Telemetry] No network POST /api/auth/login dispatched after button click",
            ]
        )
        log_path.write_text(log_content, encoding="utf-8")

    return {
        "screenshot": {
            "rel": screenshot_rel,
            "size": screenshot_path.stat().st_size,
        },
        "log": {
            "rel": log_rel,
            "size": log_path.stat().st_size,
        },
    }


def seed_sample_data(app: Flask) -> None:
    """Populate initial demo users, projects, bugs, steps, evidence, and audit history."""
    from models import (
        Bug,
        BugHistory,
        Comment,
        Environment,
        Evidence,
        Notification,
        Project,
        ProjectMember,
        ReproductionStep,
        User,
    )
    from services.bug_validation import calculate_confidence_score

    if User.query.first() is not None:
        return

    admin = User(
        name="Meera Nair",
        email="admin@reprocase.local",
        role="admin",
        job_title="QA Lead & Release Manager",
    )
    admin.set_password("Admin@123")

    tester = User(
        name="Ananya Rao",
        email="tester@reprocase.local",
        role="tester",
        job_title="Senior QA Engineer",
    )
    tester.set_password("Tester@123")

    dev = User(
        name="Karthik Menon",
        email="dev@reprocase.local",
        role="developer",
        job_title="Full-Stack Engineer",
    )
    dev.set_password("Dev@123")

    dev2 = User(
        name="Rohan Verma",
        email="rohan.dev@reprocase.local",
        role="developer",
        job_title="Backend Engineer",
    )
    dev2.set_password("Dev@123")

    db.session.add_all([admin, tester, dev, dev2])
    db.session.flush()

    proj_portal = Project(
        project_name="Employee Portal",
        project_key="EMP",
        description="Internal HR self-service, SSO login, leave requests, and payroll notices.",
        repository_url="https://github.com/org/employee-portal",
        created_by=admin.id,
    )
    proj_checkout = Project(
        project_name="Retail Checkout Service",
        project_key="CHK",
        description="Web storefront cart, promo codes, tax calculation, and invoice PDF export.",
        repository_url="https://github.com/org/retail-checkout",
        created_by=admin.id,
    )
    proj_analytics = Project(
        project_name="Ops Telemetry Console",
        project_key="OPS",
        description="Real-time alert dashboard and CSV export pipeline for operations engineers.",
        repository_url="https://github.com/org/ops-telemetry",
        created_by=admin.id,
    )
    db.session.add_all([proj_portal, proj_checkout, proj_analytics])
    db.session.flush()

    for proj in (proj_portal, proj_checkout, proj_analytics):
        for member in (admin, tester, dev, dev2):
            db.session.add(
                ProjectMember(
                    project_id=proj.id,
                    user_id=member.id,
                    assigned_role=member.role_label,
                )
            )

    # Bug 1: Core example from ReproCase specification
    bug1 = Bug(
        bug_code="EMP-101",
        project_id=proj_portal.id,
        title="Login button not responding after entering valid credentials",
        description=(
            "On the Employee Portal sign-in view, entering valid domain credentials and "
            "clicking the primary Login button produces no navigation or loading indicator."
        ),
        affected_module="Authentication / Login",
        preconditions="User has an active employee account and clears cached session storage.",
        expected_result="User should successfully authenticate and navigate to the Employee Dashboard.",
        actual_result="Nothing happens after clicking the Login button; no XHR request is sent.",
        severity="High",
        priority="P1 - Urgent",
        status="Confirmed",
        reporter_id=tester.id,
        assignee_id=dev.id,
    )
    db.session.add(bug1)
    db.session.flush()

    b1_steps = [
        ("Open the Employee Portal login page at /portal/login.", "Login card renders with empty fields.", "URL: /portal/login"),
        ("Enter a valid username in the Email/Username input.", "Input accepts text without validation warning.", "ananya.qa@company.local"),
        ("Enter a valid password in the Password field.", "Masked characters appear.", "Valid 12-char password"),
        ("Click the Login button once.", "Button enters loading state and redirects to /dashboard.", "Click primary button"),
    ]
    created_steps = []
    for idx, (instr, exp, tdata) in enumerate(b1_steps, start=1):
        st = ReproductionStep(
            bug_id=bug1.id,
            step_number=idx,
            instruction=instr,
            expected_result=exp,
            test_data=tdata,
        )
        db.session.add(st)
        created_steps.append(st)
    db.session.flush()

    db.session.add(
        Environment(
            bug_id=bug1.id,
            browser="Google Chrome",
            browser_version="131.0",
            os="Windows 11",
            device="Desktop",
            app_version="2.4.1",
            screen_resolution="1920x1080",
            network_condition="Corporate Wi-Fi",
        )
    )

    artifacts = _create_seed_artifacts(app)
    db.session.add(
        Evidence(
            bug_id=bug1.id,
            step_id=created_steps[3].id,
            file_name="login_button_freeze.png",
            stored_name="demo_login_button_freeze.png",
            file_path=artifacts["screenshot"]["rel"],
            file_type="screenshot",
            mime_type="image/png",
            file_size=artifacts["screenshot"]["size"],
            caption="Login button remains idle after click on step 4.",
            uploaded_by=tester.id,
        )
    )
    db.session.add(
        Evidence(
            bug_id=bug1.id,
            step_id=created_steps[3].id,
            file_name="browser_console_login_error.log",
            stored_name="demo_console_login_error.log",
            file_path=artifacts["log"]["rel"],
            file_type="log",
            mime_type="text/plain",
            file_size=artifacts["log"]["size"],
            caption="Uncaught TypeError captured in Chrome DevTools console during click.",
            uploaded_by=tester.id,
        )
    )

    db.session.add(
        Comment(
            bug_id=bug1.id,
            user_id=dev.id,
            comment="Reproduced locally on Chrome 131. The csrf-token meta tag selector returns null in authHandler.js line 142.",
            comment_type="investigation",
        )
    )
    db.session.add_all(
        [
            BugHistory(
                bug_id=bug1.id,
                action_type="created",
                old_status="",
                new_status="Open",
                details="Reported EMP-101 with 4 steps and step-level console log.",
                changed_by=tester.id,
            ),
            BugHistory(
                bug_id=bug1.id,
                action_type="assignment",
                old_status="Open",
                new_status="Open",
                details="Assigned from Unassigned to Karthik Menon.",
                changed_by=admin.id,
            ),
            BugHistory(
                bug_id=bug1.id,
                action_type="status_change",
                old_status="Open",
                new_status="Confirmed",
                details="Status changed from 'Open' to 'Confirmed'. Reproduced using step 4 log.",
                changed_by=dev.id,
            ),
        ]
    )

    # Bug 2: Promo code bug
    bug2 = Bug(
        bug_code="CHK-101",
        project_id=proj_checkout.id,
        title="Applying 20% promo code twice resets shipping discount to zero",
        description="Entering a valid promotional code and clicking Apply a second time strips the free-shipping credit while keeping the percentage discount.",
        affected_module="Cart & Promotions",
        preconditions="Cart subtotal exceeds $75 so free shipping tier applies.",
        expected_result="Re-applying an already active promo code should show a notice and keep free shipping intact.",
        actual_result="Shipping fee flips from $0.00 back to $12.50 on the second Apply click.",
        severity="Critical",
        priority="P1 - Urgent",
        status="In Progress",
        reporter_id=tester.id,
        assignee_id=dev2.id,
    )
    db.session.add(bug2)
    db.session.flush()
    for idx, (instr, exp) in enumerate(
        [
            ("Add two items totaling $92.00 to the shopping cart.", "Free shipping badge appears."),
            ("Enter promo code SAVE20 and click Apply.", "Discount -$18.40 and $0.00 shipping shown."),
            ("Click Apply a second time without clearing the input.", "Total should remain unchanged."),
        ],
        start=1,
    ):
        db.session.add(
            ReproductionStep(bug_id=bug2.id, step_number=idx, instruction=instr, expected_result=exp)
        )
    db.session.add(
        Environment(
            bug_id=bug2.id,
            browser="Mozilla Firefox",
            browser_version="133.0",
            os="macOS 15.1",
            device="MacBook Pro",
            app_version="4.12.0",
        )
    )
    db.session.add(
        BugHistory(
            bug_id=bug2.id,
            action_type="created",
            old_status="",
            new_status="Open",
            details="Reported CHK-101 with cart state reproduction steps.",
            changed_by=tester.id,
        )
    )

    # Bug 3: Fixed bug
    bug3 = Bug(
        bug_code="OPS-101",
        project_id=proj_analytics.id,
        title="CSV export truncates timestamps when filter spans daylight savings shift",
        description="Exporting incident records across November DST boundary drops the UTC offset column in the downloaded CSV.",
        affected_module="Report Exporter",
        expected_result="All rows include ISO-8601 timestamps with explicit timezone suffix.",
        actual_result="Timestamps after row 40 drop timezone suffix and shift by 1 hour.",
        severity="Medium",
        priority="P3 - Normal",
        status="Fixed",
        reporter_id=tester.id,
        assignee_id=dev.id,
    )
    db.session.add(bug3)
    db.session.flush()
    db.session.add(
        ReproductionStep(
            bug_id=bug3.id,
            step_number=1,
            instruction="Open Telemetry Console > Exports and select date range Nov 1 to Nov 5.",
            expected_result="Preview displays UTC timestamps.",
        )
    )
    db.session.add(
        ReproductionStep(
            bug_id=bug3.id,
            step_number=2,
            instruction="Click Export CSV and open file in UTF-8 viewer.",
            expected_result="All timestamps retain +00:00 suffix.",
        )
    )
    db.session.add(
        Environment(
            bug_id=bug3.id,
            browser="Microsoft Edge",
            browser_version="130.0",
            os="Windows 11",
            device="Desktop",
            app_version="1.9.4",
        )
    )
    db.session.add(
        BugHistory(
            bug_id=bug3.id,
            action_type="status_change",
            old_status="In Progress",
            new_status="Fixed",
            details="Normalized all datetime exports to timezone-aware UTC ISO format.",
            changed_by=dev.id,
        )
    )

    # Bug 4: Incomplete report demonstrating completeness checker
    bug4 = Bug(
        bug_code="EMP-102",
        project_id=proj_portal.id,
        title="Leave calendar dropdown flickers on mobile",
        description="Quick report logged during smoke testing — needs detailed steps and device spec.",
        affected_module="Leave Management",
        expected_result="",
        actual_result="Dropdown closes before month can be picked.",
        severity="Low",
        priority="P4 - Low",
        status="Open",
        reporter_id=tester.id,
        assignee_id=None,
    )
    db.session.add(bug4)
    db.session.flush()
    db.session.add(
        BugHistory(
            bug_id=bug4.id,
            action_type="created",
            old_status="",
            new_status="Open",
            details="Reported EMP-102 (needs reproduction steps and environment profile).",
            changed_by=tester.id,
        )
    )

    db.session.flush()
    for bug in (bug1, bug2, bug3, bug4):
        db.session.expire(bug, ["steps", "environments", "evidence_items"])
        calculate_confidence_score(bug)

    db.session.add_all(
        [
            Notification(
                user_id=dev.id,
                bug_id=bug1.id,
                category="assignment",
                message="Meera Nair assigned EMP-101 (Login button not responding) to you.",
                is_read=False,
            ),
            Notification(
                user_id=tester.id,
                bug_id=bug3.id,
                category="status",
                message="Karthik Menon marked OPS-101 as Fixed.",
                is_read=False,
            ),
        ]
    )

    db.session.commit()


app = create_app()

def is_seed_populated() -> bool:
    """Return True when default demo workspace users already exist."""
    from models import User

    return User.query.filter_by(email="tester@reprocase.local").first() is not None


if __name__ == "__main__":
    app.run(debug=True)



def summarize_workspace_counts() -> dict[str, int]:
    """Return row counts across core ReproCase SQLite tables."""
    from models import Bug, Evidence, Project, ReproductionStep, User

    return {
        "users": User.query.count(),
        "projects": Project.query.count(),
        "bugs": Bug.query.count(),
        "steps": ReproductionStep.query.count(),
        "evidence": Evidence.query.count(),
    }

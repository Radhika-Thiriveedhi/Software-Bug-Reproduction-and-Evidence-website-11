from utils.helpers import confidence_tier


def validate_bug_submission(data: dict, steps_input: list[dict] | None = None) -> dict:
    """Validate bug report fields and warn on missing reproduction essentials."""
    errors = []
    warnings = []

    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    expected = (data.get("expected_result") or "").strip()
    actual = (data.get("actual_result") or "").strip()

    if len(title) < 6:
        errors.append("Bug title must be at least 6 characters so developers can identify the issue.")
    if not data.get("project_id"):
        errors.append("Please choose the project where this bug occurred.")

    if len(description) < 15:
        warnings.append("Description is very brief; adding context helps triage.")
    if not expected:
        warnings.append("Expected result is missing — developers need to know intended behavior.")
    if not actual:
        warnings.append("Actual result is missing — describe what happened instead.")

    non_empty_steps = [
        s for s in (steps_input or []) if (s.get("instruction") or "").strip()
    ]
    if not non_empty_steps:
        warnings.append("No reproduction steps supplied yet.")

    if not (data.get("browser") or "").strip() and not (data.get("os") or "").strip():
        warnings.append("Environment details (browser and OS) are missing.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def evaluate_bug_completeness(bug) -> dict:
    """
    Evaluate how thoroughly documented a Bug record is and compute a 0-100
    reproduction confidence score.

    This score measures documentation completeness only, never claiming that
    the defect itself has been reproduced by engineering.
    """
    title_ok = len((bug.title or "").strip()) >= 10
    desc_ok = len((bug.description or "").strip()) >= 25
    title_desc_pts = (5 if title_ok else 0) + (10 if desc_ok else 0)

    expected_ok = len((bug.expected_result or "").strip()) >= 10
    actual_ok = len((bug.actual_result or "").strip()) >= 10
    outcome_pts = (12 if expected_ok else 0) + (13 if actual_ok else 0)

    steps = list(bug.steps or [])
    step_pts = 0
    if len(steps) >= 1:
        step_pts += 10
    if len(steps) >= 2:
        step_pts += 10
    if any((s.expected_result or "").strip() or (s.test_data or "").strip() for s in steps):
        step_pts += 5

    env = bug.primary_environment
    env_pts = 0
    browser_ok = bool(env and (env.browser or "").strip())
    os_ok = bool(env and (env.os or "").strip())
    build_ok = bool(env and ((env.app_version or "").strip() or (env.device or "").strip()))
    if browser_ok:
        env_pts += 7
    if os_ok:
        env_pts += 7
    if build_ok:
        env_pts += 6

    evidence_items = list(bug.evidence_items or [])
    evidence_pts = 0
    has_evidence = len(evidence_items) >= 1
    has_step_or_log = any(
        item.step_id is not None or item.file_type == "log" for item in evidence_items
    )
    if has_evidence:
        evidence_pts += 10
    if has_step_or_log:
        evidence_pts += 5

    score = min(100, title_desc_pts + outcome_pts + step_pts + env_pts + evidence_pts)
    tier_label, tier_tone = confidence_tier(score)

    checks = [
        {
            "key": "context",
            "label": "Clear Title & Context",
            "passed": title_ok and desc_ok,
            "points": title_desc_pts,
            "max_points": 15,
            "hint": "Provide a specific title (10+ chars) and concise failure context (25+ chars).",
        },
        {
            "key": "outcomes",
            "label": "Expected vs. Actual Results",
            "passed": expected_ok and actual_ok,
            "points": outcome_pts,
            "max_points": 25,
            "hint": "State both what should happen and what occurred instead.",
        },
        {
            "key": "steps",
            "label": "Ordered Reproduction Steps (2+)",
            "passed": len(steps) >= 2 and step_pts >= 20,
            "points": step_pts,
            "max_points": 25,
            "hint": "Include at least two numbered steps with concrete actions or test data.",
        },
        {
            "key": "environment",
            "label": "Environment Profile",
            "passed": browser_ok and os_ok and build_ok,
            "points": env_pts,
            "max_points": 20,
            "hint": "Record browser, operating system, and app version or device.",
        },
        {
            "key": "evidence",
            "label": "Supporting Evidence / Step Logs",
            "passed": has_evidence and has_step_or_log,
            "points": evidence_pts,
            "max_points": 15,
            "hint": "Attach a screenshot, video, or console log (ideally linked to a step).",
        },
    ]

    missing_items = [c["hint"] for c in checks if not c["passed"]]

    return {
        "score": score,
        "tier_label": tier_label,
        "tier_tone": tier_tone,
        "disclaimer": (
            "Confidence score measures documentation completeness only — it does not "
            "indicate that a developer has reproduced the bug."
        ),
        "checks": checks,
        "missing_items": missing_items,
        "is_ready_for_triage": score >= 65 and expected_ok and actual_ok and len(steps) >= 1,
    }


def calculate_confidence_score(bug) -> int:
    """Recompute and assign the bug's stored completeness confidence score."""
    summary = evaluate_bug_completeness(bug)
    bug.confidence_score = summary["score"]
    return summary["score"]


def is_minimum_viable_bug_title(title: str | None) -> bool:
    """Return True when cleaned bug title meets minimum 6-char threshold."""
    return len((title or '').strip()) >= 6



def classify_readiness_label(score: int | float) -> str:
    """Return compact triage readiness label derived from completeness percentage."""
    val = float(score)
    if val >= 85:
        return "Triage Ready"
    if val >= 60:
        return "Reviewable"
    return "Needs Info"

import csv
import io
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from flask import current_app
from models.bug import Bug, BUG_STATUSES, SEVERITY_LEVELS
from models.evidence import Evidence
from models.project import Project
from models.reproduction_step import ReproductionStep
from utils.helpers import sanitize_csv_cell


def build_analytics_summary(project_id: int | None = None) -> dict:
    """Aggregate bug status, severity, completeness, and project metrics."""
    query = Bug.query
    if project_id:
        query = query.filter_by(project_id=project_id)

    bugs = query.order_by(Bug.created_at.desc()).all()
    total = len(bugs)

    status_counts = Counter(b.status for b in bugs)
    severity_counts = Counter(b.severity for b in bugs)

    avg_confidence = (
        round(sum(b.confidence_score for b in bugs) / total, 1) if total else 0.0
    )
    high_clarity_count = sum(1 for b in bugs if b.confidence_score >= 80)
    moderate_count = sum(1 for b in bugs if 50 <= b.confidence_score < 80)
    incomplete_count = sum(1 for b in bugs if b.confidence_score < 50)

    fixed_count = status_counts.get("Fixed", 0) + status_counts.get("Closed", 0)
    unable_count = status_counts.get("Unable to Reproduce", 0)
    open_active_count = sum(
        status_counts.get(s, 0) for s in ("Open", "Confirmed", "In Progress", "Reopened")
    )

    with_steps = sum(1 for b in bugs if len(b.steps) > 0)
    with_evidence = sum(1 for b in bugs if len(b.evidence_items) > 0)
    with_env = sum(1 for b in bugs if b.primary_environment is not None)

    projects_summary = []
    for project in Project.query.order_by(Project.project_name.asc()).all():
        p_bugs = [b for b in bugs if b.project_id == project.id] if project_id else project.bugs.all()
        p_total = len(p_bugs)
        p_avg = round(sum(b.confidence_score for b in p_bugs) / p_total, 1) if p_total else 0.0
        p_open = sum(
            1 for b in p_bugs if b.status in ("Open", "Confirmed", "In Progress", "Reopened")
        )
        projects_summary.append(
            {
                "project": project,
                "total": p_total,
                "open": p_open,
                "fixed": sum(1 for b in p_bugs if b.status in ("Fixed", "Closed")),
                "avg_confidence": p_avg,
            }
        )

    severity_breakdown = [
        {
            "label": sev,
            "count": severity_counts.get(sev, 0),
            "percent": round((severity_counts.get(sev, 0) / total) * 100, 1) if total else 0,
        }
        for sev in SEVERITY_LEVELS
    ]

    status_breakdown = [
        {
            "label": st,
            "count": status_counts.get(st, 0),
            "percent": round((status_counts.get(st, 0) / total) * 100, 1) if total else 0,
        }
        for st in BUG_STATUSES
    ]

    return {
        "total_bugs": total,
        "open_active_count": open_active_count,
        "fixed_count": fixed_count,
        "unable_count": unable_count,
        "avg_confidence": avg_confidence,
        "high_clarity_count": high_clarity_count,
        "moderate_count": moderate_count,
        "incomplete_count": incomplete_count,
        "with_steps": with_steps,
        "with_evidence": with_evidence,
        "with_env": with_env,
        "total_steps": ReproductionStep.query.count(),
        "total_evidence": Evidence.query.count(),
        "severity_breakdown": severity_breakdown,
        "status_breakdown": status_breakdown,
        "projects_summary": projects_summary,
        "bugs": bugs,
    }


def export_report_file(fmt: str = "csv", project_id: int | None = None) -> tuple[Path, str]:
    """Generate and persist a structured CSV or JSON report inside exports/reports/."""
    summary = build_analytics_summary(project_id=project_id)
    bugs = summary["bugs"]

    export_dir = Path(current_app.config["EXPORT_FOLDER"]).resolve()
    export_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    scope = f"project_{project_id}" if project_id else "all_projects"

    if fmt == "json":
        filename = f"reprocase_report_{scope}_{stamp}.json"
        target = export_dir / filename
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_bugs": summary["total_bugs"],
            "avg_confidence_score": summary["avg_confidence"],
            "bugs": [
                {
                    "bug_code": b.display_key,
                    "title": b.title,
                    "project": b.project.project_name if b.project else "",
                    "affected_module": b.affected_module,
                    "severity": b.severity,
                    "priority": b.priority,
                    "status": b.status,
                    "confidence_score": b.confidence_score,
                    "reporter": b.reporter.name if b.reporter else "",
                    "assignee": b.assignee.name if b.assignee else "Unassigned",
                    "steps_count": len(b.steps),
                    "evidence_count": len(b.evidence_items),
                    "environment": b.primary_environment.summary if b.primary_environment else "",
                    "expected_result": b.expected_result,
                    "actual_result": b.actual_result,
                }
                for b in bugs
            ],
        }
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return target, "application/json"

    filename = f"reprocase_report_{scope}_{stamp}.csv"
    target = export_dir / filename
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Bug Key",
            "Title",
            "Project",
            "Module",
            "Severity",
            "Priority",
            "Status",
            "Confidence Score (%)",
            "Steps Count",
            "Evidence Count",
            "Environment",
            "Reporter",
            "Assignee",
            "Expected Result",
            "Actual Result",
        ]
    )
    for b in bugs:
        writer.writerow(
            [
                sanitize_csv_cell(b.display_key),
                sanitize_csv_cell(b.title),
                sanitize_csv_cell(b.project.project_name if b.project else ""),
                sanitize_csv_cell(b.affected_module),
                sanitize_csv_cell(b.severity),
                sanitize_csv_cell(b.priority),
                sanitize_csv_cell(b.status),
                b.confidence_score,
                len(b.steps),
                len(b.evidence_items),
                sanitize_csv_cell(b.primary_environment.summary if b.primary_environment else ""),
                sanitize_csv_cell(b.reporter.name if b.reporter else ""),
                sanitize_csv_cell(b.assignee.name if b.assignee else "Unassigned"),
                sanitize_csv_cell(b.expected_result),
                sanitize_csv_cell(b.actual_result),
            ]
        )
    target.write_text(output.getvalue(), encoding="utf-8-sig")
    return target, "text/csv"

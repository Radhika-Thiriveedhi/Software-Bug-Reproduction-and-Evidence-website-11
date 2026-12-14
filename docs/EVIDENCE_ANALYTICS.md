# ReproCase Evidence & Triage Analytics Guide

Evidence telemetry measures how thoroughly diagnostic logs, screenshots, and video proofs support defect reproduction steps.

## Metrics
- **Step-Linked Coverage**: Artifacts explicitly pinned to a `ReproductionStep.id`.
- **Triage Readiness Ratio**: Share of project defects holding completeness score >= 80%.
- **Urgent Unassigned Queue**: Critical or High severity defects lacking a developer assignee.

## JSON Endpoints
- `GET /api/projects/<project_id>/triage-metrics`
- `GET /api/bugs/<bug_id>/evidence-coverage`

- Query helper `list_critical_unassigned_bugs` bounds `limit` safely within `[1, 50]`.
- Full pytest regression verified at Day 1 milestone.

# ReproCase JSON API Reference

| Endpoint | Method | Auth Required | Purpose |
| --- | --- | --- | --- |
| `/health` | `GET` | No | Database liveness probe |
| `/api/summary` | `GET` | Yes | Global bug clarity and status counts |
| `/api/projects/<id>/summary` | `GET` | Yes | Per-project defect summary |
| `/api/bugs/<id>/dossier` | `GET` | Yes | Reproduction completeness & steps count |
| `/api/bugs/<id>/history` | `GET` | Yes | Chronological bug audit timeline |
| `/api/reproduction/stats` | `GET` | Yes | Step coverage metrics |
| `/api/projects/<id>/triage-metrics` | `GET` | Yes | Urgent backlog and triage ratio |
| `/api/projects/<id>/environments` | `GET` | Yes | Browser and OS matrix counts |
| `/api/bugs/<id>/evidence-coverage` | `GET` | Yes | Step-linked proof coverage |
| `/api/bugs/<id>/step-summary` | `GET` | Yes | Actionable reproduction readiness |

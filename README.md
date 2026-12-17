# ReproCase — Software Bug Reproduction & Evidence Platform

ReproCase is a Flask and SQLite web application designed for QA testers, developers, and engineering leads to document defects with clear reproduction steps, environment profiles, expected vs. actual results, and step-level diagnostic evidence.

## Key Capabilities

- **Structured Bug Intake**: Captures title, module, preconditions, expected vs. actual behavior, severity, priority, and ordered steps.
- **Reproduction Completeness Checker & Confidence Score**: Scores bug reports from 0–100% based on supplied documentation (explicitly measuring report completeness, not reproduction outcome).
- **Duplicate Bug Finder**: Uses pure-Python token similarity, sequence matching, and module overlap to suggest similar existing reports before duplicates are filed.
- **Step-Level Evidence Vault**: Links screenshots, videos, console logs (with inline line-numbered viewer and error highlighting), and attachments to specific reproduction steps or the overall report.
- **Developer Verification Checklist**: Interactive step-by-step walkthrough where developers record per-step outcomes and update defect status.
- **Bug History Timeline & Notifications**: Full audit log of status changes, developer assignments, step updates, comments, and uploads.
- **Role-Based Workbenches & QA Reports**: Tailored views for Tester, Developer, and Administrator roles plus CSV/JSON exports.

## Tech Stack

- **Backend**: Python 3.11+, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF
- **Database**: SQLite (`instance/reprocase.db`)
- **Frontend**: Server-rendered Jinja2 HTML, custom Warm Paper & Terracotta CSS, Vanilla JavaScript
- **Testing**: PyTest

## Quick Start

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

### Local Demo Accounts (Seeded Automatically on First Run)

| Role | Email | Password |
| :--- | :--- | :--- |
| QA Tester | `tester@reprocase.local` | `Tester@123` |
| Developer | `dev@reprocase.local` | `Dev@123` |
| Administrator | `admin@reprocase.local` | `Admin@123` |

## Running Tests

```bash
pytest -v
```

## Architecture, Security & QA Docs

- [Architecture Specification](docs/ARCHITECTURE.md) & [API Reference](docs/API_REFERENCE.md)
- [Security Posture](docs/SECURITY.md), [Testing Guide](docs/TESTING.md), and [Scoring Methodology](docs/REPRODUCTION_SCORING.md)
- Verification suite: `python scripts/check_quality.py`, `python scripts/verify_platform.py`, and `pytest -v`.

- Zero multi-line code or HTML duplication enforced via SQLAlchemy mixins and Jinja2 macros.
- Production readiness checklist: [Deployment](docs/DEPLOYMENT.md).

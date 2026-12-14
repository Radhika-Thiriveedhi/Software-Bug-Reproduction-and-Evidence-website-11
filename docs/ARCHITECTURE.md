# ReproCase Architecture Specification

- **Models (`models/`)**: Declarative SQLAlchemy entities backed by `TimestampMixin` and `MutableTimestampMixin` (`models/mixins.py`).
- **Services (`services/`)**: Completeness scoring (`bug_validation.py`), similarity duplicate finder (`duplicate_detection.py`), reproduction step sequencing (`reproduction_service.py`), evidence storage (`evidence_service.py`), status workflow (`bug_status_service.py`), and exports (`report_service.py`).
- **Routes (`routes/`)**: Role-guarded blueprints with shared Jinja2 UI macros (`templates/_macros.html`).

# Changelog
Campus Feedback Collector API

## v1.0.0 - 2026-12-18 (local release candidate/tag)
- Added generated OpenAPI 3.1 specification, API guide, security notes and reliability SLOs.
- Added CI pipeline for linting, contract drift, automated tests, coverage gate, vulnerability scan, and Docker build/HTTP smoke.
- Added one-worker non-root container, configurable port/database/limits and local credentials helper.
- Actual local verification evidence included. GitHub PRs, review and hosted CI runs remain to be performed after pushing.

## Development milestones before v1.0.0
- feature/api: created feedback CRUD subset, versioned paths, SQLite, users/admin roles, ownership, validation and API tests.
- feature/reliability: body size limits, per-identity rate limiting, JSON logs, request correlation and stability tests.
- feature/delivery: final contract, delivery tooling, verification evidence and documentation.

Version format: MAJOR.MINOR.PATCH. A future incompatible API contract increments MAJOR; compatible additions increment MINOR; fixes increment PATCH. The annotated v1.0.0 tag marks the tested final content on feature/delivery; push it after the feature PRs are merged.

# Verification Report
Campus Feedback Collector API | v1.0.0 | Aysel Yusifova | M666i5

## Automated quality checks
| Check | Outcome | Evidence |
|---|---|---|
| Ruff lint | PASS | linter.txt |
| Runtime vs committed OpenAPI | PASS | openapi_check.txt |
| Automated behavioral tests | 45 passed | test_run.txt |
| Combined line/branch coverage | 94.58% (rounded tool output 95%) | coverage.txt, coverage.json |
| Dependency audit | 13 Linux runtime packages, 0 known findings, exit 0 | dependency_audit.json |
| Local Uvicorn HTTP smoke | PASS, health/create/detail/admin list | http_smoke.txt, structured_logs.jsonl |
| Synthetic SLO checks | 100/100 health probes; p95 GET 3.590 ms (500 rows) | slo_benchmark.json |
| Docker build / container HTTP smoke | Not run locally; configured as CI job | Dockerfile, ci.yml |
| Remote GitHub Actions and PR review | Pending push and user-managed PRs | .github/workflows/ci.yml, Collaboration.md |

Tests run using clean Python 3.12 virtual environment and pinned requirements-dev.txt. Coverage target is >=85%; line/branch metrics reflect tests over src, not standalone server process or container. Warnings: upstream AnyIO/pytest CallSpec2 alias and Starlette httpx TestClient deprecation. Both are warnings, not failures; migrate test transport/plugin on future compatible upgrade.

## Test group coverage
| Group | Expected behavior |
|---|---|
| Health and CRUD subset | public readiness, submit/show/list, category filter and persistence |
| Authorization | missing/wrong key -> 401; wrong role -> 403; foreign owner -> 404; admin read authorized |
| Validation | strict 1-5 rating, text 1-1000, enum categories, unknown fields, malformed JSON, query and path boundaries |
| Error resilience | simulated SQLite errors -> 503; simulated unexpected exception -> 500; no sensitive details |
| Rate limiting | 2-request fixture, next request -> 429, independent identity, time-window reset |
| Payload and logging | oversized content-length/chunked -> 413; correlation ID, no credentials or feedback text in log |
| Configuration and docs | reject invalid keys, limits and paths; spec exactly matches live routes |

Actual evidence lives in docs/evidence. Re-run with python -m coverage run -m pytest -q and python -m coverage report. CI runs linter, automated tests, coverage gate, dependency scan and container smoke for push/pull_request. A scan finding or failed check fails that job. After GitHub upload, inspect Actions and review each real result.

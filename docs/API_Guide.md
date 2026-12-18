# API contract and architecture
Campus Feedback Collector API | v1.0.0 | Aysel Yusifova | M666i5

## Purpose and scope
A small REST service for students and staff to submit feedback about campus services, events and digital platforms. A coordinator (administrator) can review all feedback. The prototype intentionally omits user registration, editing/deletion, attachments, analytics and external deployment. SQLite stores synthetic demonstration records.

## Endpoints
| Method | Versioned path | Authorized actor | Success |
|---|---|---|---|
| GET | /v1/health | Public | 200, storage reachable |
| POST | /v1/feedback | User | 201, new feedback |
| GET | /v1/feedback | User | 200, own feedback, paginated |
| GET | /v1/feedback/{feedback_id} | Owner or admin | 200, matching record |
| GET | /v1/admin/feedback | Admin | 200, all feedback, optional category filter |

The five operations use four unique paths. The generated OpenAPI 3.1 contract lives in docs/openapi.json; interactive Swagger UI is at /docs. /openapi.json exposes the same runtime schema. Verification: python scripts/export_openapi.py --check.

## Data and validation
Feedback records have id, owner_id (derived exclusively from authenticated identity), category, integer rating, message and UTC created_at. Categories: service, event, platform, other. Rating is strict integer 1-5; text is trimmed, 1-1000 characters; unknown body fields are rejected. Limit: 1-100 (default 20); offset: 0-10000 (default 0). All list results sort by most recent ID first. Detail IDs must be positive integers. Request bodies are capped at MAX_BODY_BYTES (default 16384).

A typical request body is {"category":"event","rating":5,"message":"Useful workshop"}. Use X-API-Key with a generated credential for protected routes. Never send keys using the URL. Authenticated identity determines ownership. Example response status 201 with JSON feedback record and X-Request-ID. No editing or deletion operation is published.

## Error contract
Every application-handled error returns an error object with code and message; no raw validation inputs, SQL diagnostics or stack traces in the HTTP body. Example: {"error":{"code":"NOT_FOUND","message":"Resource not found"}}.
| Status | Code | Meaning |
|---|---|---|
| 401 | UNAUTHENTICATED | Missing or invalid API key |
| 403 | FORBIDDEN | Valid identity, wrong role |
| 404 | NOT_FOUND | Missing record, other owner or unknown path |
| 405 | METHOD_NOT_ALLOWED | Unsupported HTTP method |
| 413 | PAYLOAD_TOO_LARGE | Body exceeds configured limit |
| 422 | VALIDATION_ERROR | Malformed JSON or schema/query/path validation failure |
| 429 | RATE_LIMITED | Valid identity exceeds rate; Retry-After supplied |
| 500 | INTERNAL_ERROR | Unexpected application error |
| 503 | STORAGE_UNAVAILABLE | SQLite unavailable or query failed |

## Architecture
Request -> RequestPolicyMiddleware (body limit, ID, telemetry) -> FastAPI routes and dependency authentication/rate limit -> Database gateway -> SQLite file. Pydantic request schemas reject invalid data. Exception handlers normalize client errors and storage failures. Local environment settings determine credentials, port, database and limits. One Uvicorn worker is used because the rate limiter is process-local. No cloud deployment is required.

# Reliability and Service Level Objectives
Campus Feedback Collector API | v1.0.0 | Aysel Yusifova | M666i5

## Service objectives
| SLI / SLO | Target and measurement | Rationale |
|---|---|---|
| SLO-01 Availability | At least 99.5% successful GET /v1/health probes over rolling 30 days; probe every minute from outside the service. A success is HTTP 200 within 2 seconds, with status=ok. | A feedback service should be available during campus events, while allowing reasonable maintenance for a small service. |
| SLO-02 Latency | p95 <=250 ms for successful GET /v1/feedback requests over rolling 24 hours, on a single worker with typical load and up to 500 stored feedback records in the assessed prototype. Measure end-to-end response duration with a load/probe client; structured server latency helps diagnosis. | Users expect near-instant browsing; 250 ms gives headroom for local SQLite and validation. |

No production monitoring or long-period service data is collected; these are targets, not claims of achieved real-world uptime.

## Implemented reliability
- GET /v1/health is public and performs a SELECT against the feedback table; returns 503 on storage error.
- Per-identity sliding-window limiter defaults to 30 valid-key requests per 60 seconds; returns HTTP 429 and Retry-After. Tests cover bucket boundaries, isolation and header.
- POST body-size cap (default 16 KiB) handles content-length and chunked requests; payloads over cap return 413. SQLite lock timeout is two seconds. Controlled SQLite failures return 503 and unexpected errors return 500.
- Every completed HTTP request emits JSON telemetry: timestamp, event, request_id, HTTP method, route template (not raw URL), status, duration_ms. Response X-Request-ID enables correlation.
- Docker healthcheck probes the same health path. One worker preserves local limiter semantics; multi-instance deployment would require centralized state.

## Actual local benchmark
500 synthetic stored records; 100 sequential health requests and 100 successful paginated GET requests via FastAPI TestClient. Results in docs/evidence/slo_benchmark.json. Reproduce with python scripts/benchmark.py. It checks the prototype under controlled conditions; network latency, multi-user concurrency, long-term availability, container scheduling and external dependencies were not measured. Actual HTTP smoke test against a local Uvicorn server passed; sanitized JSON logs are in docs/evidence/structured_logs.jsonl.

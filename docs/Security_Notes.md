# Security Notes
Campus Feedback Collector API | v1.0.0 | Aysel Yusifova | M666i5

**Threat model:** an unauthorized visitor, a user attempting cross-account access, malicious input, spam or accidental disclosure. The prototype runs in a trusted local environment and must not be treated as production security certification.

| Risk | Mitigation and verification |
|---|---|
| Credential compromise | API keys generated with secrets.token_hex(32), provided through API_KEYS_JSON at runtime; no literal production or demo key in code, docs or Docker image. Authentication indexes SHA-256 digests of configured keys. Missing/invalid keys return 401. Rotate environment credentials and restart when needed. |
| Broken access control | User/admin roles, ownership derived from identity (not request). Users can only list own feedback; foreign or absent detail returns the same 404. Admin can read all and is denied user submission. Authorization tests exercise both valid and invalid roles. |
| Injection and malformed data | Parameterized SQL; fixed filter fragments; strict rating/category/text/extra-field validation; bounded pagination; uniform errors. SQL-like message is stored as literal text in a regression test. |
| Abuse and denial of service | Sliding 60-second per-identity limiter; Retry-After on 429, request body cap (including chunked data) and SQLite lock timeout. In-memory counters and one worker. Invalid keys and public health are not throttled; production needs proxy/IP rate limiting and upstream timeouts. |
| Information leakage | Structured logs exclude keys, body, owner, raw URL and query. IDs correlate requests; response errors avoid internal details. Do not share local credentials or place them in Git. Restrict database file access. |
| Dependency risks | Runtime package versions pinned; automated pip-audit scans the runtime dependency list and fails on known issues. Docker uses a non-root UID. Rebuild and rescan on updates. |

## Actual dependency scan - 18 December 2026
Command: python -m pip_audit -r requirements.txt --no-deps --disable-pip --progress-spinner off --format json
Result: 13 Linux runtime packages checked; 0 known vulnerabilities reported; exit status 0. No vulnerability remediation needed for this run. The conditional Windows-only colorama dependency is excluded by Linux evaluation. Evidence: docs/evidence/dependency_audit.json and dependency_audit.stderr.txt. The scanner advises hash locking; hashes, container OS package scanning and dev-tool scans are not implemented. Do not interpret a clean database scan as proof of security.

## Residual risks and next actions
Use TLS/HTTPS, external secret management, centralized rate limiting and monitoring, backups, data retention and security review before network deployment. API keys are not user passwords or a substitute for institutional SSO. Rotate compromised keys promptly. Do not store sensitive personal content in feedback. No real institutional data was used.

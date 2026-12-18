# Campus Feedback Collector API (CFCA)

**Modern Software Engineering - Project Assessment 2**  
**Student:** Aysel Yusifova | **Group:** M666i5  
**Version:** v1.0.0 | **Project:** Individual draft (group-of-two requirement requires instructor approval)

A compact REST API for collecting campus feedback. Users submit ratings and comments, read only their own records, and administrators review all records. Built with Python 3.12, FastAPI, SQLite, Uvicorn, Docker and GitHub Actions.

## Run locally
From the extracted project root (working branch: feature/delivery):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/run_demo.py
```

On Linux/macOS use `source .venv/bin/activate`. If PowerShell activation is blocked, run `.venv\Scripts\python.exe` in place of `python` for the following commands.

The demo helper generates new random user and administrator credentials and shows them in your local terminal. It never writes credentials to the repository. Open **http://127.0.0.1:8080/docs**, click **Authorize**, paste the user API key, then use POST /v1/feedback with:

```json
{"category":"event","rating":5,"message":"Useful workshop"}
```

Use GET /v1/feedback to verify the record. Authorize with the administrator key and call GET /v1/admin/feedback. Use GET /v1/health without a key. When using curl or Postman, send **X-API-Key** as a request header, not a query parameter. Keep keys private.

### Configuration
| Environment variable | Meaning |
|---|---|
| API_KEYS_JSON | Required JSON mapping of random API keys to user_id and role (user/admin). Generate locally using python scripts/generate_keys.py. No hardcoded credentials. |
| DATABASE_PATH | SQLite path, default ./feedback.db (container /data/feedback.db) |
| PORT | Listen port, default 8080 |
| RATE_LIMIT_PER_MINUTE | Default 30 authenticated requests per identity/60 sec |
| MAX_BODY_BYTES | Default 16384 bytes for POST bodies |

To supply credentials manually, in PowerShell:
```powershell
$env:API_KEYS_JSON = python scripts/generate_keys.py
$env:PORT = "8080"
python -m uvicorn src.app:create_from_env --factory --host 127.0.0.1 --port $env:PORT --no-access-log
```
For testing, inspect your locally generated key mapping in your own terminal only; never paste secrets into GitHub. Regenerating keys invalidates previous tokens but stable demo user IDs retain their feedback. Configure secure secrets externally before any real deployment.

## Docker
Build and start (Docker Desktop running):
```powershell
docker build -t campus-feedback:1.0.0 .
$env:API_KEYS_JSON = python scripts/generate_keys.py
docker run --rm --name campus-feedback -p 127.0.0.1:8080:8080 --env API_KEYS_JSON -v campus-feedback-data:/data campus-feedback:1.0.0
```

Container listens on configurable PORT and uses the named volume for persistent SQLite. Run as non-root UID 10001; public health check is built into the image. For a different port pass `-e PORT=9090 -p 127.0.0.1:9090:9090`. The Dockerfile and GitHub smoke job are provided; Docker daemon was not available in the draft environment, so remote CI execution is required to validate the image.

## Test and quality gates
```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check src tests scripts
python scripts/export_openapi.py --check
python -m coverage run -m pytest -q
python -m coverage report --fail-under=85
python -m pip_audit -r requirements.txt --no-deps --disable-pip --progress-spinner off
python scripts/benchmark.py
```

Actual local draft: 45 tests passed, approximately 95% combined coverage, 13 runtime dependencies scanned with zero known vulnerabilities reported, HTTP smoke passed. Results in docs/evidence/. CI workflow runs on push and pull_request and fails on quality gate failures.

## API
| Method | Path | Role |
|---|---|---|
| GET | /v1/health | Public |
| POST | /v1/feedback | User |
| GET | /v1/feedback | User |
| GET | /v1/feedback/{feedback_id} | Owner/admin |
| GET | /v1/admin/feedback | Admin |

## Documentation
- docs/openapi.json: generated OpenAPI specification
- docs/API_Guide.md: endpoint/error contract
- docs/Security_Notes.md: threat model and dependency scan
- docs/SLO.md: measurable reliability objectives and observability
- docs/CHANGELOG.md: version history
- docs/Collaboration.md: PR and review plan, AI disclosure
- docs/Verification.md and docs/evidence/: actual local results
- docs/Assessment_Report.pdf: consolidated academic report

## Submission: preserve Git and use actual pull requests
Extract full ZIP including hidden .git directory. The main branch is **initial scaffolding only**; feature/delivery contains the tested complete project. Push main and all branches, then create and merge three actual GitHub pull requests in order: feature/api, feature/reliability, feature/delivery, each into main. Choose merge commit (not squash/rebase), wait for CI, and obtain a real review where possible. Push tag v1.0.0 after merging. Do not directly push the final feature branch to main or create fabricated PR/review evidence. See docs/Collaboration.md. Consult instructor about the two-person requirement and AI assistance.

## Limitations and disclosure
Single-process, local prototype, no actual cloud deployment, no long-period SLO data. The scan covers the Linux runtime requirements and does not certify the service. This is an AI-assisted engineering draft with actual executed tests and Git history, not independently performed student development. Aysel must verify, understand and honestly present the work; no second member or peer review is claimed.

"""Versioned feedback endpoints, ownership enforcement, and uniform errors."""

import hashlib
import logging
import sqlite3
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Path, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from starlette.exceptions import HTTPException

from .config import Identity, Settings
from .db import Database
from .models import Category, ErrorEnvelope, Feedback, FeedbackInput, FeedbackList, Health
from .reliability import RequestPolicyMiddleware, SlidingLimiter

HEADER = APIKeyHeader(name="X-API-Key", auto_error=False, scheme_name="ApiKeyAuth")

ERRORS = {
    401: ("UNAUTHENTICATED", "A valid API key is required"),
    403: ("FORBIDDEN", "This action is not permitted for the current role"),
    404: ("NOT_FOUND", "Resource not found"),
    405: ("METHOD_NOT_ALLOWED", "Method not allowed"),
    413: ("PAYLOAD_TOO_LARGE", "Request body is too large"),
    422: ("VALIDATION_ERROR", "Request validation failed"),
    429: ("RATE_LIMITED", "Request rate limit exceeded"),
    500: ("INTERNAL_ERROR", "Unexpected server error"),
    503: ("STORAGE_UNAVAILABLE", "Storage is temporarily unavailable"),
}

def error_response(status, headers=None):
    code, message = ERRORS.get(status, ("HTTP_ERROR", "Request could not be completed"))
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message}},
        headers=headers,
    )

def responses(*statuses):
    result = {status: {"model": ErrorEnvelope, "description": ERRORS[status][1]}
              for status in statuses}
    if 429 in result:
        result[429]["headers"] = {"Retry-After": {
            "description": "Seconds until the next request is admitted",
            "schema": {"type": "integer", "minimum": 1},
        }}
    return result

def create_app(settings: Settings) -> FastAPI:
    db = Database(settings.db_path)
    key_index = {hashlib.sha256(k.encode()).digest(): v for k, v in settings.keys.items()}

    @asynccontextmanager
    async def lifespan(app):
        db.initialize()
        yield

    app = FastAPI(
        title="Campus Feedback Collector API", version="1.0.0",
        description="Collect campus feedback with per-user access and administrator oversight.",
        lifespan=lifespan,
    )
    app.state.db = db
    limiter = SlidingLimiter(settings.requests_per_minute)
    app.add_middleware(RequestPolicyMiddleware, max_body_bytes=settings.max_body_bytes)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return error_response(422)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return error_response(exc.status_code, exc.headers)

    @app.exception_handler(sqlite3.Error)
    async def db_error(request, exc):
        return error_response(503)

    @app.exception_handler(Exception)
    async def unexpected_error(request, exc):
        return error_response(500, {"X-Request-ID": request.scope.get("request_id", "")})

    def authenticate(key: Annotated[str | None, Depends(HEADER)]) -> Identity:
        if not key:
            raise HTTPException(401)
        identity = key_index.get(hashlib.sha256(key.encode()).digest())
        if identity is None:
            raise HTTPException(401)
        allowed, retry = limiter.allow((identity.user_id, identity.role))
        if not allowed:
            raise HTTPException(429, headers={"Retry-After": str(retry)})
        return identity

    def require_role(actor: Identity, role: str):
        if actor.role != role:
            raise HTTPException(403)

    Auth = Annotated[Identity, Depends(authenticate)]

    @app.get("/v1/health", response_model=Health, responses=responses(503, 500), tags=["System"])
    def health():
        db.health()
        return {"status": "ok"}

    @app.post("/v1/feedback", status_code=201, response_model=Feedback,
              responses=responses(401, 403, 413, 422, 429, 503, 500), tags=["Feedback"])
    def submit(body: FeedbackInput, actor: Auth):
        require_role(actor, "user")
        return db.create(actor.user_id, body.category.value, body.rating, body.message)

    @app.get("/v1/feedback", response_model=FeedbackList,
             responses=responses(401, 403, 422, 429, 503, 500), tags=["Feedback"])
    def own_feedback(
        actor: Auth, limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ):
        require_role(actor, "user")
        return {"items": db.list(owner=actor.user_id, limit=limit, offset=offset),
                "limit": limit, "offset": offset}

    @app.get("/v1/feedback/{feedback_id}", response_model=Feedback,
             responses=responses(401, 404, 422, 429, 503, 500), tags=["Feedback"])
    def detail(actor: Auth, feedback_id: Annotated[int, Path(ge=1)]):
        item = db.get(feedback_id)
        if item is None or (actor.role != "admin" and item["owner_id"] != actor.user_id):
            raise HTTPException(404)
        return item

    @app.get("/v1/admin/feedback", response_model=FeedbackList,
             responses=responses(401, 403, 422, 429, 503, 500), tags=["Admin"])
    def admin_feedback(
        actor: Auth, category: Category | None = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ):
        require_role(actor, "admin")
        return {"items": db.list(category=category.value if category else None,
                                 limit=limit, offset=offset), "limit": limit, "offset": offset}

    original_openapi = app.openapi

    def documented_openapi():
        schema = original_openapi()
        for path in schema["paths"].values():
            for operation in path.values():
                for response in operation["responses"].values():
                    response.setdefault("headers", {})["X-Request-ID"] = {
                        "description": "Server-generated correlation identifier",
                        "schema": {"type": "string"},
                    }
        return schema

    app.openapi = documented_openapi
    return app

def create_from_env():
    # Uvicorn's normal access log is disabled by the deployment command.
    # One dedicated handler emits only sanitized JSON request records.
    request_logger = logging.getLogger("campus_feedback.requests")
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    request_logger.handlers = [handler]
    request_logger.setLevel(logging.INFO)
    request_logger.propagate = False
    return create_app(Settings.from_env())

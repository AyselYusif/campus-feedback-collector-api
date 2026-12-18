"""Bounded per-identity rate limiting and privacy-preserving request telemetry."""
import json
import logging
import math
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone

logger = logging.getLogger("campus_feedback.requests")


class SlidingLimiter:
    """One process, one 60-second window, bounded by configured identity count."""

    def __init__(self, limit, *, clock=time.monotonic):
        self.limit = limit
        self.clock = clock
        self.buckets = {}
        self.lock = threading.Lock()

    def allow(self, identity):
        with self.lock:
            now = self.clock()
            bucket = self.buckets.setdefault(identity, deque())
            while bucket and bucket[0] <= now - 60:
                bucket.popleft()
            if len(bucket) >= self.limit:
                return False, max(1, math.ceil(60 - (now - bucket[0])))
            bucket.append(now)
            return True, 0


class RequestPolicyMiddleware:
    """Cap POST body (including streaming bodies), emit JSON logs and request IDs."""

    def __init__(self, app, *, max_body_bytes):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex
        scope["request_id"] = request_id
        start = time.monotonic()
        status = 500

        async def tracked_send(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"] = list(message.get("headers", [])) + [
                    (b"x-request-id", request_id.encode())
                ]
            await send(message)

        async def reject():
            payload=json.dumps({"error": {"code": "PAYLOAD_TOO_LARGE",
                                         "message": "Request body is too large"}}).encode()
            await tracked_send({"type": "http.response.start", "status": 413,
                                "headers": [(b"content-type", b"application/json"),
                                            (b"content-length", str(len(payload)).encode())]})
            await tracked_send({"type": "http.response.body", "body": payload})

        try:
            if scope.get("method") == "POST":
                content_length = dict(scope.get("headers", [])).get(b"content-length")
                if content_length and content_length.isdigit() and int(content_length) > self.max_body_bytes:
                    await reject()
                    return
                events, total = [], 0
                while True:
                    event = await receive()
                    if event["type"] == "http.disconnect":
                        status = 499
                        return
                    total += len(event.get("body", b""))
                    if total > self.max_body_bytes:
                        await reject()
                        return
                    events.append(event)
                    if not event.get("more_body", False):
                        break
                # Preserve streaming semantics while limiting buffered bytes.
                pending = deque(events)
                async def replay():
                    if pending:
                        return pending.popleft()
                    return await receive()
                await self.app(scope, replay, tracked_send)
            else:
                await self.app(scope, receive, tracked_send)
        finally:
            route = scope.get("route")
            logger.info(json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "event": "http_request",
                "request_id": request_id,
                "method": scope.get("method", "UNKNOWN"),
                "route": getattr(route, "path", "unmatched"),
                "status": status,
                "duration_ms": round((time.monotonic() - start) * 1000, 3),
            }, separators=(",", ":")))

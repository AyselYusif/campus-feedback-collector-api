"""Real HTTP smoke check; works against local service or Docker (no credentials printed)."""
import json
import os
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

BASE = os.environ.get("SERVICE_URL", "http://127.0.0.1:8080")
keys = json.loads(os.environ["API_KEYS_JSON"])
user = next(k for k, v in keys.items() if v["role"] == "user")
admin = next(k for k, v in keys.items() if v["role"] == "admin")

def request(path, key=None, body=None):
    headers = {}
    if key:
        headers["X-API-Key"] = key
    if body is not None:
        headers["Content-Type"] = "application/json"
    with urlopen(Request(BASE + path, headers=headers,
                         data=json.dumps(body).encode() if body is not None else None),
                 timeout=3) as response:
        return response.status, json.loads(response.read())

if __name__ == "__main__":
    for _ in range(30):
        try:
            status, health = request("/v1/health")
            if status == 200 and health["status"] == "ok":
                break
        except (URLError, TimeoutError, OSError):
            pass
        time.sleep(0.5)
    else:
        raise SystemExit("Health check did not become ready")
    status, row = request("/v1/feedback", user, {
        "category": "event", "rating": 5, "message": "Smoke test: synthetic feedback"})
    assert status == 201
    assert request("/v1/feedback/" + str(row["id"]), user)[1]["id"] == row["id"]
    assert any(x["id"] == row["id"] for x in request("/v1/admin/feedback", admin)[1]["items"])
    print("HTTP smoke check: health, create, detail and admin list PASS")

import json
import logging

import pytest
from fastapi.testclient import TestClient
from test_api import VALID, assert_error

from src.app import create_app
from src.config import Settings
from src.reliability import SlidingLimiter


def test_rate_limit_window_and_isolation():
    now=[0.0]
    limiter=SlidingLimiter(2,clock=lambda:now[0])
    assert limiter.allow("alice")==(True,0)
    assert limiter.allow("alice")==(True,0)
    assert limiter.allow("alice")==(False,60)
    assert limiter.allow("bob")==(True,0)
    now[0]=59.5
    assert limiter.allow("alice")==(False,1)
    now[0]=60
    assert limiter.allow("alice")==(True,0)

def test_api_rate_limit_and_public_health(context,headers):
    _,_,_,cfg=context
    config=Settings(cfg.db_path,cfg.keys,requests_per_minute=2)
    with TestClient(create_app(config)) as client:
        for _ in range(2):
            assert client.get("/v1/feedback",headers=headers["alice"]).status_code==200
        blocked=client.get("/v1/feedback",headers=headers["alice"])
        assert_error(blocked,429,"RATE_LIMITED")
        assert 1<=int(blocked.headers["Retry-After"])<=60
        assert client.get("/v1/feedback",headers=headers["bob"]).status_code==200
        assert client.get("/v1/health").status_code==200

def test_large_body_content_length(context,headers):
    client=context[0]
    assert_error(client.post("/v1/feedback", headers=headers["alice"], content=b"x"*17000),
                 413,"PAYLOAD_TOO_LARGE")

def test_large_chunked_body(context,headers):
    client=context[0]
    def stream():
        yield b"x"*10000
        yield b"x"*10000
    assert_error(client.post("/v1/feedback",headers=headers["alice"],content=stream()),
                 413,"PAYLOAD_TOO_LARGE")

def test_structured_logs_and_no_credentials(context,headers,caplog):
    client=context[0]
    caplog.set_level(logging.INFO, logger="campus_feedback.requests")
    r=client.post("/v1/feedback",headers=headers["alice"],json=VALID)
    assert r.status_code==201
    entries=[json.loads(rec.message) for rec in caplog.records if rec.name=="campus_feedback.requests"]
    event=entries[-1]
    assert event["request_id"]==r.headers["X-Request-ID"]
    assert event["event"]=="http_request" and event["status"]==201
    assert event["method"]=="POST" and event["route"]=="/v1/feedback"
    assert event["duration_ms"]>=0 and event["timestamp"]
    assert headers["alice"]["X-API-Key"] not in caplog.text
    assert VALID["message"] not in caplog.text
    assert "alice" not in caplog.text

def test_error_has_correlation_id(context,headers):
    r=context[0].get("/v1/feedback",headers={})
    assert_error(r,401,"UNAUTHENTICATED")
    assert len(r.headers["X-Request-ID"])==32

@pytest.mark.parametrize("env,value",[
    ("RATE_LIMIT_PER_MINUTE","0"),("RATE_LIMIT_PER_MINUTE","bad"),
    ("MAX_BODY_BYTES","1"),("MAX_BODY_BYTES","bad"),
    ("DATABASE_PATH",""),("DATABASE_PATH",":memory:"),
])
def test_invalid_config(context, monkeypatch, env, value):
    config=context[3]
    monkeypatch.setenv("API_KEYS_JSON",json.dumps({k:{"user_id":v.user_id,"role":v.role} for k,v in config.keys.items()}))
    monkeypatch.setenv(env,value)
    with pytest.raises(ValueError):
        Settings.from_env()

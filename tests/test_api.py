import json
import secrets
import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.config import Settings

VALID = {"category": "event", "rating": 5, "message": "Useful workshop"}

def submit(client, headers, **changes):
    return client.post("/v1/feedback", headers=headers, json={**VALID, **changes})

def assert_error(response, status, code):
    assert response.status_code == status, response.text
    assert set(response.json()) == {"error"}
    assert response.json()["error"]["code"] == code
    assert response.json()["error"]["message"]

def test_health_public(context):
    assert context[0].get("/v1/health").json() == {"status": "ok"}

def test_submit_detail_and_trim(context, headers):
    client = context[0]
    r = submit(client, headers["alice"], message="  good  ")
    assert r.status_code == 201
    data = r.json()
    assert (data["owner_id"], data["message"], data["rating"]) == ("alice", "good", 5)
    assert client.get(f"/v1/feedback/{data['id']}", headers=headers["alice"]).json() == data
    assert client.get(f"/v1/feedback/{data['id']}", headers=headers["admin"]).json() == data

def test_owner_isolation_and_admin_access(context, headers):
    client = context[0]
    a = submit(client, headers["alice"]).json()
    b = submit(client, headers["bob"], category="service").json()
    assert_error(client.get(f"/v1/feedback/{b['id']}", headers=headers["alice"]), 404, "NOT_FOUND")
    assert_error(client.get(f"/v1/feedback/{a['id']}", headers=headers["bob"]), 404, "NOT_FOUND")
    assert [r["id"] for r in client.get("/v1/feedback", headers=headers["alice"]).json()["items"]] == [a["id"]]
    assert {r["id"] for r in client.get("/v1/admin/feedback", headers=headers["admin"]).json()["items"]} == {a["id"], b["id"]}
    filtered = client.get("/v1/admin/feedback?category=event", headers=headers["admin"]).json()
    assert [r["id"] for r in filtered["items"]] == [a["id"]]

@pytest.mark.parametrize("path,method", [
    ("/v1/feedback", "GET"), ("/v1/feedback", "POST"),
    ("/v1/feedback/1", "GET"), ("/v1/admin/feedback", "GET"),
])
def test_auth_required(context, path, method):
    client = context[0]
    args = {"json": VALID} if method == "POST" else {}
    assert_error(client.request(method,path,**args), 401, "UNAUTHENTICATED")
    assert_error(client.request(method,path,headers={"X-API-Key": secrets.token_hex(32)},**args),401,"UNAUTHENTICATED")

def test_roles(context, headers):
    client = context[0]
    assert_error(client.get("/v1/admin/feedback",headers=headers["alice"]),403,"FORBIDDEN")
    assert_error(client.get("/v1/feedback",headers=headers["admin"]),403,"FORBIDDEN")
    assert_error(submit(client, headers["admin"]),403,"FORBIDDEN")

@pytest.mark.parametrize("changes", [
    {"rating":0}, {"rating":6}, {"rating":True}, {"rating":"5"},
    {"category":"unknown"}, {"message":" "}, {"message":"x"*1001},
    {"owner_id":"bob"}, {"message":None}, {"category":None}
])
def test_validation(context, headers, changes):
    assert_error(submit(context[0], headers["alice"], **changes),422,"VALIDATION_ERROR")

def test_boundaries(context, headers):
    client = context[0]
    assert submit(client,headers["alice"],rating=1,message="x").status_code == 201
    assert submit(client,headers["alice"],rating=5,message="x"*1000).status_code == 201

def test_missing_fields_and_bad_json(context, headers):
    client=context[0]
    assert_error(client.post("/v1/feedback",headers=headers["alice"],json={"rating":4}),422,"VALIDATION_ERROR")
    assert_error(client.post("/v1/feedback",headers={**headers["alice"],"Content-Type":"application/json"},content="{"),422,"VALIDATION_ERROR")

def test_pagination(context,headers):
    client=context[0]
    ids=[submit(client,headers["alice"]).json()["id"] for _ in range(3)]
    page=client.get("/v1/feedback?limit=1&offset=1",headers=headers["alice"]).json()
    assert page["items"][0]["id"] == ids[1] and page["limit"] == 1 and page["offset"] == 1
    assert client.get("/v1/feedback?offset=100",headers=headers["alice"]).json()["items"] == []

@pytest.mark.parametrize("query", ["limit=0","limit=101","offset=-1","offset=10001","limit=a"])
def test_pagination_validation(context,headers,query):
    assert_error(context[0].get("/v1/feedback?"+query,headers=headers["alice"]),422,"VALIDATION_ERROR")

def test_invalid_paths_and_filter(context,headers):
    client=context[0]
    assert_error(client.get("/v1/feedback/0",headers=headers["alice"]),422,"VALIDATION_ERROR")
    assert_error(client.get("/v1/feedback/1000",headers=headers["alice"]),404,"NOT_FOUND")
    assert_error(client.get("/v1/admin/feedback?category=bad",headers=headers["admin"]),422,"VALIDATION_ERROR")
    assert_error(client.get("/v1/nonexistent"),404,"NOT_FOUND")
    assert_error(client.delete("/v1/feedback",headers=headers["alice"]),405,"METHOD_NOT_ALLOWED")

def test_sql_injection_is_data_and_persistence(context,headers):
    client,app,_,settings=context
    msg="'); DROP TABLE feedback; --"
    r=submit(client,headers["alice"],message=msg).json()
    with TestClient(create_app(settings)) as restarted:
        assert restarted.get(f"/v1/feedback/{r['id']}",headers=headers["alice"]).json()["message"] == msg
    assert app.state.db.health() is None

def test_db_error_handled(context,headers,monkeypatch):
    client,app,_,_=context
    def fail(*args,**kwargs):
        raise sqlite3.OperationalError("private filesystem detail")
    monkeypatch.setattr(app.state.db,"health",fail)
    assert_error(client.get("/v1/health"),503,"STORAGE_UNAVAILABLE")
    monkeypatch.setattr(app.state.db,"list",fail)
    assert_error(client.get("/v1/feedback",headers=headers["alice"]),503,"STORAGE_UNAVAILABLE")

def test_unexpected_error_handled(context,headers,monkeypatch):
    client,app,_,_=context
    def fail(*args,**kwargs):
        raise RuntimeError("secret detail")
    monkeypatch.setattr(app.state.db,"list",fail)
    assert_error(client.get("/v1/feedback",headers=headers["alice"]),500,"INTERNAL_ERROR")

def test_openapi_runtime(context):
    spec=context[1].openapi()
    assert spec["info"]["version"]=="1.0.0"
    assert set(spec["paths"]) == {"/v1/health","/v1/feedback","/v1/feedback/{feedback_id}","/v1/admin/feedback"}
    assert spec["components"]["securitySchemes"]["ApiKeyAuth"]["name"]=="X-API-Key"
    assert spec["paths"]["/v1/feedback"]["post"]["security"]==[{"ApiKeyAuth":[]}]
    assert not spec["paths"]["/v1/health"]["get"].get("security")

def test_env_configuration(monkeypatch,tmp_path):
    user,admin=secrets.token_hex(32),secrets.token_hex(32)
    m={user:{"user_id":"student","role":"user"},admin:{"user_id":"reviewer","role":"admin"}}
    monkeypatch.setenv("API_KEYS_JSON",json.dumps(m))
    monkeypatch.setenv("DATABASE_PATH",str(tmp_path/"p.db"))
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE","15")
    monkeypatch.setenv("MAX_BODY_BYTES","2048")
    settings=Settings.from_env()
    assert settings.keys[user].role=="user" and settings.requests_per_minute==15
    assert settings.max_body_bytes==2048 and settings.db_path.name=="p.db"
    for invalid in ("", "bad", "[]", "{}", json.dumps({"short":{"user_id":"x","role":"user"}}),
                    json.dumps({user:{"user_id":"x","role":"unknown"}}),json.dumps({user:{"user_id":"a","role":"user"}})):
        monkeypatch.setenv("API_KEYS_JSON",invalid)
        with pytest.raises(ValueError):
            Settings.from_env()

def test_committed_openapi_is_runtime_contract(context):
    from pathlib import Path
    spec = json.loads((Path(__file__).resolve().parents[1]/"docs"/"openapi.json").read_text())
    assert spec == context[1].openapi()
    assert "413" in spec["paths"]["/v1/feedback"]["post"]["responses"]
    assert "429" in spec["paths"]["/v1/feedback"]["get"]["responses"]

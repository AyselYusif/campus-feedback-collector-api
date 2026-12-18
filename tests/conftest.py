import secrets

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.config import Identity, Settings


@pytest.fixture
def context(tmp_path):
    keys = {name: secrets.token_hex(32) for name in ("alice", "bob", "admin")}
    config = Settings(
        tmp_path / "feedback.db",
        {token: Identity(name, "admin" if name == "admin" else "user")
         for name, token in keys.items()},
        requests_per_minute=100,
    )
    app = create_app(config)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, app, keys, config

@pytest.fixture
def headers(context):
    return {name: {"X-API-Key": key} for name, key in context[2].items()}

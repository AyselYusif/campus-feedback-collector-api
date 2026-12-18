"""Validated environment configuration; credentials have no embedded defaults."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class Identity:
    user_id: str
    role: str


@dataclass(frozen=True)
class Settings:
    db_path: Path
    keys: Mapping[str, Identity]
    requests_per_minute: int = 30
    max_body_bytes: int = 16384

    @classmethod
    def from_env(cls) -> Settings:
        raw = os.environ.get("API_KEYS_JSON")
        if not raw:
            raise ValueError("API_KEYS_JSON must be provided")
        try:
            items = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("API_KEYS_JSON must be valid JSON") from exc
        if not isinstance(items, dict) or not items:
            raise ValueError("API_KEYS_JSON must contain a nonempty object")
        identities = {}
        for key, value in items.items():
            if not isinstance(key, str) or len(key) < 32 or not key.isascii() or not key.isalnum():
                raise ValueError("API keys must be at least 32 ASCII alphanumeric characters")
            if not isinstance(value, dict) or set(value) != {"user_id", "role"}:
                raise ValueError("Each API key must map to user_id and role")
            user_id, role = value["user_id"], value["role"]
            if (
                not isinstance(user_id, str)
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", user_id)
                or role not in ("user", "admin")
            ):
                raise ValueError("Invalid identity or role in API_KEYS_JSON")
            identities[key] = Identity(user_id, role)
        if not any(i.role == "user" for i in identities.values()):
            raise ValueError("At least one user identity is required")
        if not any(i.role == "admin" for i in identities.values()):
            raise ValueError("At least one admin identity is required")
        try:
            limit = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "30"))
            body = int(os.environ.get("MAX_BODY_BYTES", "16384"))
        except ValueError as exc:
            raise ValueError("Rate and body limits must be integers") from exc
        if not 1 <= limit <= 10000 or not 1024 <= body <= 1048576:
            raise ValueError("Rate or body limit outside supported range")
        db_path = os.environ.get("DATABASE_PATH", "./feedback.db")
        if not db_path or db_path == ":memory:":
            raise ValueError("DATABASE_PATH must identify a persistent file")
        return cls(Path(db_path), MappingProxyType(identities), limit, body)

"""Export deterministic specification from actual FastAPI routes; no credentials saved."""
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.app import create_app  # noqa: E402
from src.config import Identity, Settings  # noqa: E402

root = Path(__file__).resolve().parents[1]
config = Settings(root / "unused.db", {secrets.token_hex(32): Identity("example", "user")})
spec = create_app(config).openapi()
out = root / "docs" / "openapi.json"
content = json.dumps(spec, indent=2, sort_keys=True) + "\n"
if "--check" in sys.argv:
    if not out.exists() or out.read_text() != content:
        raise SystemExit("OpenAPI specification differs from runtime")
    print("OpenAPI matches the live route specification")
else:
    out.write_text(content)
    print("Wrote docs/openapi.json")

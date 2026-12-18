"""Start local service with newly generated ephemeral credentials."""
import json
import os
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_keys import new_keys  # noqa: E402

if __name__ == "__main__":
    if "API_KEYS_JSON" not in os.environ:
        keys = new_keys()
        os.environ["API_KEYS_JSON"] = json.dumps(keys)
        print("Temporary local demo credentials (not persisted by this script):", flush=True)
        for token, identity in keys.items():
            print(f"{identity['role']}: {token}", flush=True)
    else:
        print("Using API_KEYS_JSON supplied by the operator.", flush=True)
    port = int(os.environ.get("PORT", "8080"))
    print(f"Open http://127.0.0.1:{port}/docs to try the API", flush=True)
    uvicorn.run("src.app:create_from_env", factory=True, host="127.0.0.1", port=port,
                workers=1, access_log=False)

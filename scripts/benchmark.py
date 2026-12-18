"""Reproducible local synthetic SLO checks; not a production uptime claim."""
import json
import math
import secrets
import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.app import create_app  # noqa: E402
from src.config import Identity, Settings  # noqa: E402


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        token=secrets.token_hex(32)
        app=create_app(Settings(Path(tmp)/"bench.db",{token:Identity("bench","user")},
                                requests_per_minute=1000))
        with TestClient(app) as client:
            for n in range(500):
                app.state.db.create("bench","event",4,f"Synthetic row {n}")
            probes=100
            health_pass=sum(client.get("/v1/health").status_code==200 for _ in range(probes))
            samples=[]
            for _ in range(100):
                t=time.perf_counter()
                r=client.get("/v1/feedback?limit=20",headers={"X-API-Key":token})
                assert r.status_code==200 and len(r.json()["items"])==20
                samples.append((time.perf_counter()-t)*1000)
            p95=sorted(samples)[math.ceil(.95*len(samples))-1]
            return {"synthetic_rows":500,"health_probes":probes,"health_passed":health_pass,
                    "get_requests":len(samples),"p95_ms":round(p95,3),"max_ms":round(max(samples),3),
                    "target_p95_ms":250,"target_health_success_pct":99.5,
                    "method":"sequential in-process TestClient; fixture excluded"}

if __name__=="__main__":
    results=benchmark()
    print(json.dumps(results,indent=2))
    if results["p95_ms"]>250 or results["health_passed"]/results["health_probes"]<.995:
        raise SystemExit(1)

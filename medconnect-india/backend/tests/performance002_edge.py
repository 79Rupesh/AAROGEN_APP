"""Loopback-only TLS and browser timing."""

import json
import ssl
import subprocess
from time import perf_counter as now, sleep
import httpx

from integration_stage import ROOT, ORIGIN, clean_env
from performance001 import stats, write


def collect(ca, login):
    out = {}
    with httpx.Client(
        verify=ssl.create_default_context(cafile=str(ca)),
        base_url=ORIGIN,
        timeout=10,
        trust_env=False,
    ) as client:
        assert client.get("https://127.0.0.1:18444/login").status_code == 200
        assert client.post("/api/v1/auth/login", json=login).status_code == 200
        for path in (
            "/api/v1/auth/me",
            "/api/v1/patients/card",
            "/api/v1/patients/me/reports",
            "/nest-health",
        ):
            times = []
            for _ in range(12):
                tick = now()
                result = client.get(path)
                times.append(1000 * (now() - tick))
                assert result.status_code == 200, (path, result.status_code)
                if path.endswith("reports"):
                    assert result.json() == []
                sleep(0.15)
            out[path] = stats(times)
        assert (
            client.post(
                "/api/v1/auth/logout", headers={"X-CSRF-Token": client.cookies["csrf_token"]}
            ).status_code
            == 200
        )
        assert client.get("/api/v1/auth/me").status_code == 401
    write("https", out)
    result = subprocess.run(
        ["node", "e2e/performance002.mjs"],
        input=json.dumps(login).encode(),
        cwd=ROOT / "frontend",
        env=clean_env(),
        timeout=300,
        check=True,
        stdout=subprocess.PIPE,
    )
    write(
        "browser",
        {
            key: {field: stats([r[field] for r in rows]) for field in rows[0]}
            for key, rows in json.loads(result.stdout).items()
        },
    )

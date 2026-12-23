"""Loopback edge only. Called after performance001.guard() by the parity runner."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import ssl
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

import httpx

from integration_stage import ROOT, ORIGIN, start, free_port, launch, clean_env
from performance001 import stats, write, footprint


def run():
    perf = Path(os.environ["PERF_RESULTS"]).parent
    web = perf.parent / "qa-final-001/src/next-fixed/.next/standalone"
    for build in ("before", "after"):
        page = perf / ("vite-" + build)
        assert (web / "server.js").is_file() and (page / "index.html").is_file()
        with TemporaryDirectory(prefix="bench-edge-") as tmp, ExitStack() as stack:
            folder = Path(tmp)
            port, nxt = free_port(), free_port()
            launch(
                stack,
                folder,
                "vite",
                [
                    "node",
                    "node_modules/vite/bin/vite.js",
                    "preview",
                    "--outDir",
                    str(page),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--strictPort",
                ],
                clean_env(),
                ROOT / "frontend-vite",
                f"http://127.0.0.1:{port}/login",
            )
            launch(
                stack,
                folder,
                "next",
                ["node", "server.js"],
                clean_env()
                | dict(HOSTNAME="127.0.0.1", PORT=str(nxt), NEXT_TELEMETRY_DISABLED="1"),
                web,
                f"http://127.0.0.1:{nxt}/",
            )
            root, _ = start(stack, folder / "tls", free_port(), port, next_port=nxt)
            measurements = {"initial": footprint()}
            with httpx.Client(
                verify=ssl.create_default_context(cafile=str(root)),
                base_url=ORIGIN,
                timeout=10,
                trust_env=False,
            ) as client:
                assert client.get("https://127.0.0.1:18444/login").status_code == 200
                for route in ["/nest-health", "/api/v1/ready"]:
                    samples = []
                    for _ in range(20):
                        tick = perf_counter()
                        reply = client.get(route)
                        samples.append(1000 * (perf_counter() - tick))
                        assert reply.status_code == 200
                        sleep(0.1)
                    measurements[route] = stats(samples)
            result = subprocess.run(
                ["node", "e2e/performance001.mjs"],
                cwd=ROOT / "frontend",
                env=clean_env(),
                timeout=220,
                check=True,
                stdout=subprocess.PIPE,
            )
            for client, rows in json.loads(result.stdout).items():
                measurements[client] = {
                    key: stats([r[key] for r in rows if key in r])
                    for key in sorted(set().union(*rows))
                }
            measurements["end"] = footprint()
            write(build, measurements)

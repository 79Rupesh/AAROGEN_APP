"""TEST ONLY. Validate staging offline or explicitly run a bounded local Compose smoke on an approved host."""

import argparse
import os
from pathlib import Path
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import time

import httpx
import psutil
import yaml
from staging_preflight import ROOT, _StrictSafeLoader

COMPOSE = ROOT / "infrastructure/docker/docker-compose.staging.yml"


def check_config():
    services = yaml.load(COMPOSE.read_text(encoding="utf8"), Loader=_StrictSafeLoader)["services"]
    assert services["backend"]["environment"]["SMS_PROVIDER"] == "mock"
    for role in ("backend", "backend-nest", "worker", "migrate"):
        assert services[role]["environment"]["ENVIRONMENT"] == "testing"
    redis = services["redis"]
    assert "requirepass" in " ".join(redis["command"]) and "appendonly yes" in " ".join(
        redis["command"]
    )
    assert redis["deploy"]["resources"]["limits"]["memory"] == "256M"
    for name, s in services.items():
        if s.get("ports"):
            assert name in ("nginx", "prometheus", "grafana") and all(
                str(p).startswith("127.0.0.1:") for p in s["ports"]
            )
        assert s.get("network_mode") != "host" and not s.get("privileged")
    print("TEST ONLY compose static checks passed", len(services), "services")


def smoke():
    sys.path.insert(0, str(ROOT / "backend/tests"))
    from integration_stage import issue, clean_env

    if not shutil.which("docker") or os.getenv("DOCKER_HOST") or os.getenv("DOCKER_CONTEXT"):
        raise RuntimeError("Local default Docker engine required")
    if (
        psutil.virtual_memory().total < 15 * 2**30
        or psutil.virtual_memory().available < 6 * 2**30
        or psutil.disk_usage(tempfile.gettempdir()).free < 30 * 2**30
        or psutil.cpu_percent(4) >= 75
    ):
        raise RuntimeError("Insufficient staging reserve")
    with tempfile.TemporaryDirectory(prefix="p2-") as scratch:
        cert = Path(scratch) / "cert"
        cert.mkdir(mode=0o700)
        issue(cert)
        env = clean_env()
        for name in (
            "POSTGRES_ADMIN_PASSWORD",
            "POSTGRES_MIGRATOR_PASSWORD",
            "POSTGRES_APP_PASSWORD",
            "POSTGRES_READER_PASSWORD",
            "POSTGRES_WORKER_PASSWORD",
            "REDIS_PASSWORD",
            "SECRET_KEY",
            "OTP_PEPPER",
            "G2_TEST_SOURCE_KEY",
            "G2_TEST_ACK_KEY",
            "GRAFANA_ADMIN_PASSWORD",
        ):
            env[name] = secrets.token_hex(32)
        env["TEST_ONLY_CERT_DIR"] = cert.as_posix()
        blank = cert.parent / "empty.env"
        blank.touch()
        project = "p2test" + secrets.token_hex(10)
        base = [
            "docker",
            "--context",
            "default",
            "compose",
            "--env-file",
            str(blank),
            "-f",
            str(COMPOSE),
            "-p",
            project,
        ]

        def run(*args, timeout=90):
            proc = subprocess.run(
                [*base, *args], cwd=ROOT, env=env, capture_output=True, timeout=timeout, check=False
            )
            if proc.returncode:
                raise RuntimeError("Local Compose failed at " + args[0])
            return proc.stdout

        run("config", "--quiet")
        if run("ps", "--all", "-q").strip():
            raise RuntimeError("Project must be empty")
        try:
            run("up", "-d", "--build", "--pull", "never", timeout=900)
            with httpx.Client(
                verify=ssl.create_default_context(cafile=str(cert / "root.pem")),
                trust_env=False,
                timeout=4,
            ) as client:
                for _ in range(45):
                    try:
                        if client.get("https://127.0.0.1:18443/api/v1/ready").status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(2)
                else:
                    raise RuntimeError("Readiness deadline")
                assert client.get("https://127.0.0.1:18443/api/v1/auth/me").status_code == 401
            assert run("exec", "-T", "redis", "redis-cli", "ping").strip() == b"PONG"
            print(
                "TEST ONLY local readiness, unauthorized denial and authenticated Redis ping passed"
            )
        finally:
            # Only the fresh random project and its synthetic volumes.
            run("down", "--volumes", timeout=120)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-local-smoke", action="store_true")
    args = parser.parse_args()
    if not __debug__ or os.environ.get("ENVIRONMENT") != "testing":
        raise RuntimeError("Use testing mode with assertions")
    check_config()
    if args.approved_local_smoke:
        smoke()

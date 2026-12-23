"""Offline TEST ONLY API contracts and dependency evidence. Writes no environment or connection data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata as packages
import json
import os
from pathlib import Path
import secrets
import sys
import tomllib

from packaging.requirements import Requirement
import yaml

ROOT = Path(__file__).resolve().parents[1]


def write(place, data):
    place.write_text(
        json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
        encoding="utf8",
    )


def contracts(out):
    # No DB startup. Only in-memory API schema generation under test settings.
    for k in tuple(os.environ):
        if k.upper() not in {
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "TEMP",
            "TMP",
            "COMSPEC",
            "HOMEDRIVE",
            "HOMEPATH",
            "PATHEXT",
            "SYSTEMDRIVE",
        }:
            del os.environ[k]
    os.environ.update(
        ENVIRONMENT="testing",
        AAROGEN_INTEGRATION="TEST_ONLY",
        INTEGRATION_JOB="TEST_ONLY",
        SMS_PROVIDER="mock",
        DEBUG="false",
        SECRET_KEY=secrets.token_hex(32),
        OTP_PEPPER=secrets.token_hex(32),
        G2_TEST_SOURCE_KEY=secrets.token_hex(32),
        G2_TEST_ACK_KEY=secrets.token_hex(32),
        ALLOWED_HOSTS='["127.0.0.1"]',
        CORS_ORIGINS='["https://127.0.0.1:18443"]',
        DATABASE_URL="postgresql+psycopg://medconnect_app_user:"
        + secrets.token_hex(24)
        + "@127.0.0.1:1/aarogen_auth004_test",
    )
    sys.path.insert(0, str(ROOT / "backend"))
    sys.path.insert(0, str(ROOT / "lab-gateway"))
    from app.integration import create_app
    from app.main import app

    mounted = create_app()
    all_routes = []
    for owner, service in {
        "main": app,
        "edge": mounted,
        **mounted.state.owners,
    }.items():
        spec = service.openapi()
        ids = set()
        for url, operations in spec["paths"].items():
            for method, op in operations.items():
                if method not in {
                    "get",
                    "put",
                    "post",
                    "patch",
                    "delete",
                    "head",
                    "options",
                }:
                    continue
                key = op["operationId"]
                if key in ids:
                    raise RuntimeError(f"Duplicate operation in {owner}")
                ids.add(key)
                all_routes.append([owner, method.upper(), url, key])
        if any(
            os.environ[k] in json.dumps(spec)
            for k in (
                "SECRET_KEY",
                "OTP_PEPPER",
                "G2_TEST_SOURCE_KEY",
                "G2_TEST_ACK_KEY",
                "DATABASE_URL",
            )
        ):
            raise ValueError("Unexpected runtime value in schema")
        write(out / f"openapi-{owner}.json", spec)
        print(owner, len(ids))
    with (out / "api-routes.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["application", "method", "route", "operation"])
        w.writerows(sorted(all_routes))
        w.writerow(["nest-parity", "GET", "/api/v1/auth/me", "read-only"])
        w.writerow(["nest-parity", "GET", "/api/v1/health", "health"])


def dependencies(out):
    items = {}
    for name in ("frontend", "frontend-vite", "apps/desktop", "backend-nest"):
        p = ROOT / name / "package-lock.json"
        lock = json.loads(p.read_text(encoding="utf8"))["packages"]
        if (
            lock[""]["version"]
            != json.loads((p.parent / "package.json").read_text())["version"]
        ):
            raise ValueError("Package lock version mismatch")
        entries = []
        for path, row in lock.items():
            if not path:
                continue
            package = row.get("name", path.rsplit("node_modules/", 1)[-1])
            if row.get("resolved", "").startswith(
                "https://registry.npmjs.org/"
            ) and not row.get("integrity"):
                raise ValueError(f"Missing npm integrity for {package}")
            entries.append((package, row["version"]))
        items[name.replace("/", "-")] = (p, entries)
    p = ROOT / "apps/desktop/src-tauri/Cargo.lock"
    items["desktop-rust"] = (
        p,
        [(v["name"], v["version"]) for v in tomllib.loads(p.read_text())["package"]],
    )
    p = ROOT / "apps/android/pubspec.lock"
    items["android-flutter"] = (
        p,
        [
            (k, v["version"])
            for k, v in yaml.safe_load(p.read_text())["packages"].items()
        ],
    )
    findings = []
    for label, path in [
        ("backend-python", "backend/requirements.txt"),
        ("gateway-python", "lab-gateway/requirements-gateway002.lock"),
    ]:
        p = ROOT / path
        entries = []
        for line in p.read_text(encoding="utf8").splitlines():
            line = line.split("#")[0].strip()
            if not line or line.startswith("-"):
                continue
            req = Requirement(line)
            if req.marker and not req.marker.evaluate():
                continue
            try:
                actual = packages.version(req.name)
            except packages.PackageNotFoundError:
                findings.append([label, req.name, "missing"])
                continue
            if actual not in req.specifier:
                findings.append(
                    [label, req.name, "version mismatch", actual, str(req.specifier)]
                )
            entries.append((req.name, actual))
        items[label] = (p, entries)
    for label, (p, entries) in items.items():
        components = [
            {"type": "library", "name": name, "version": version}
            for name, version in sorted(set(entries))
        ]
        write(
            out / (label + ".cdx.json"),
            {
                "bomFormat": "CycloneDX",
                "specVersion": "1.5",
                "version": 1,
                "metadata": {
                    "properties": [
                        {"name": "source", "value": p.relative_to(ROOT).as_posix()},
                        {
                            "name": "source.sha256",
                            "value": hashlib.sha256(p.read_bytes()).hexdigest(),
                        },
                    ]
                },
                "components": components,
            },
        )
        print(label, len(components))
    write(out / "dependency-conflicts.json", findings)
    if findings:
        print("Dependency findings", len(findings))
        return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("contracts", "dependencies"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    sys.exit((contracts if args.kind == "contracts" else dependencies)(args.output))

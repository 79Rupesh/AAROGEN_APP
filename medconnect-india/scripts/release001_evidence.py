"""Package allowlisted TEST ONLY contracts, inventories and redacted run outcomes."""

import argparse
import csv
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

from check_gateway002_export import SENSITIVE
from release001_manifest import sha, ROOT


def summaries(logs):
    # Export only the controlled exit marker. Never copy arbitrary log lines.
    rows = []
    for file in sorted(logs.glob("r01-*.log")):
        name = file.stem[4:]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,45}", name) or file.is_symlink():
            raise ValueError("Unexpected log input")
        with file.open("rb") as stream:
            head = stream.read(2)
            stream.seek(max(0, file.stat().st_size - 512))
            tail = stream.read()
        content = tail.decode(
            "utf-16"
            if head == b"\xff\xfe" and len(tail) < 512
            else "utf-16-le"
            if head == b"\xff\xfe"
            else "utf-8",
            errors="replace",
        )
        end = re.search(
            r"(?:^|\n)END " + re.escape(name) + r" exit=(-?\d+) elapsed=(\d+)s\s*\Z",
            content,
        )
        rows.append(
            {
                "run": name,
                "exit": int(end[1]) if end else None,
                "elapsed_seconds": int(end[2]) if end else None,
            }
        )
    if not rows:
        raise ValueError("No run evidence")
    return rows


def make(root, logs):
    members = {}
    for app in ("main", "api", "edge", "phr", "sandbox"):
        name = "api/openapi-" + app + ".json"
        members[name] = (root / "reports" / name).read_bytes()
        if "paths" not in json.loads(members[name]):
            raise ValueError(name)
    index = "api/api-routes.csv"
    members[index] = (root / "reports" / index).read_bytes()
    routes = list(csv.reader(io.StringIO(members[index].decode("utf8"))))
    if routes[0] != ["application", "method", "route", "operation"] or any(
        len(row) != 4 or any(x.startswith(("=", "+", "-", "@")) for x in row)
        for row in routes
    ):
        raise ValueError("Unexpected API inventory")
    for app in (
        "backend-python",
        "gateway-python",
        "apps-desktop",
        "desktop-rust",
        "frontend",
        "frontend-vite",
        "backend-nest",
        "android-flutter",
    ):
        name = "sbom/" + app + ".cdx.json"
        members[name] = (root / "reports" / name).read_bytes()
        bom = json.loads(members[name])
        props = {p["name"]: p["value"] for p in bom["metadata"]["properties"]}
        source = (ROOT / props["source"]).resolve(strict=True)
        if not source.is_relative_to(ROOT) or sha(source) != props["source.sha256"]:
            raise ValueError("Stale dependency inventory " + app)
    conflicts = "sbom/dependency-conflicts.json"
    members[conflicts] = (root / "reports" / conflicts).read_bytes()
    if json.loads(members[conflicts]) != []:
        raise ValueError("Unresolved dependency conflicts")
    for title in ("SECURITY_SCAN", "TEST_REPORT", "BACKEND_READINESS", "RELEASE_GATES"):
        doc = "AAROGEN_RELEASE_001_" + title + ".md"
        members[doc] = (ROOT / "documentation" / doc).read_bytes()
    runs = summaries(logs)
    members["run-exits.json"] = json.dumps(runs, indent=2).encode("ascii")
    for name, data in members.items():
        if SENSITIVE.search(data) or re.search(
            rb"(?i)(postgresql(?:\+psycopg)?://[^\s/]+:[^\s/]+@|"
            rb'"type"\s*:\s*"service_account")',
            data,
        ):
            raise ValueError("Sensitive marker in " + name)
    out = root / "packages/AAROGEN-Evidence-RELEASE-001-TEST-ONLY.zip"
    with ZipFile(out, "x", compression=ZIP_DEFLATED) as archive:
        for name, data in sorted(members.items()):
            archive.writestr(name, data)
    with ZipFile(out) as archive:
        if archive.testzip() or any(archive.read(n) != b for n, b in members.items()):
            raise ValueError("Evidence round trip failed")
    print(
        "TEST ONLY",
        len(members),
        "files,",
        len(runs),
        "run summaries,",
        len(routes) - 1,
        "operation rows",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("logs", type=Path)
    args = cli.parse_args()
    make(args.release, args.logs)

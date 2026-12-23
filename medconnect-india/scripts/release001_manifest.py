"""Create or independently recheck an inventory of TEST ONLY packages. Never grants authorization."""

from datetime import datetime, timezone
import argparse
import hashlib
import json
import platform
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "AAROGEN_RELEASE_001_ARTIFACT_MANIFEST.json"
LABEL = "RELEASE-001"
EXPECTED = {
    *(
        "AAROGEN-0.10.6-18-TEST-ONLY-app-" + name
        for name in ("debug.apk", "profile.apk", "release.apk", "release.aab")
    ),
    *(
        "AAROGEN-0.4.8-TEST-ONLY-" + name
        for name in (
            "debug-x64.exe",
            "debug-x64-setup.exe",
            "release-x64.exe",
            "release-x64-setup.exe",
            "release-x64.msi",
        )
    ),
    "AAROGEN-GATEWAY-RELEASE-001-TEST-ONLY.pyz",
    "AAROGEN-Next-0.1.0-TEST-ONLY.zip",
    "AAROGEN-Vite-0.1.0-TEST-ONLY.zip",
    "AAROGEN-Evidence-RELEASE-001-TEST-ONLY.zip",
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Invalid package path")
    if (
        not re.fullmatch(r"AAROGEN-[a-zA-Z0-9._+-]+", path.name)
        or "TEST-ONLY" not in path.name
    ):
        raise ValueError("Unexpected package name")
    if path.suffix in (".apk", ".aab", ".zip", ".pyz"):
        with ZipFile(path) as z:
            if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
                raise ValueError("Corrupt archive")
            for name in z.namelist():
                if (
                    name.startswith(("/", "\\"))
                    or "\\" in name
                    or ".." in name.split("/")
                    or ":" in name
                ):
                    raise ValueError("Unsafe archive entry")
                base = Path(name).name.casefold()
                if (
                    base.startswith(".env")
                    or base in {".npmrc", "local.properties", "google-services.json"}
                    or Path(name).suffix.lower()
                    in (
                        ".jks",
                        ".pfx",
                        ".keystore",
                        ".pem",
                        ".key",
                        ".p12",
                        ".dump",
                        ".env",
                    )
                ):
                    raise ValueError("Sensitive file in package")
            if path.suffix in (".apk", ".aab"):
                abis = sorted(
                    {
                        name.split("/")[-2]
                        for name in z.namelist()
                        if name.endswith("/libflutter.so")
                    }
                )
                if set(abis) != {"arm64-v8a", "armeabi-v7a", "x86_64"}:
                    raise ValueError("Unexpected Flutter ABI")
                return abis
    return []


def revision():
    p = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True
    )
    return p.stdout.strip() if not p.returncode else None


def describe(path, evidence):
    abis = inspect(path)
    app, ver, build, osname, arch = "AAROGEN", "0.1.0", LABEL, "Web", "browser"
    signing = "unsigned"
    if abis:
        app, ver, build, osname, arch = (
            "AAROGEN Android",
            "0.10.6",
            "18",
            "Android",
            ",".join(abis),
        )
        signing = "TEST ONLY debug identity"
    elif path.suffix in (".exe", ".msi"):
        app, ver, osname, arch = "AAROGEN Desktop Test", "0.4.8", "Windows", "x86_64"
    elif path.suffix == ".pyz":
        app, ver, osname, arch = (
            "AAROGEN Gateway",
            "0.3.0",
            "Python 3.14",
            "portable source",
        )
    elif "-Next-" in path.name:
        app, arch = "AAROGEN Next.js", "Windows x64 Node 24 and browser"
    elif "-Vite-" in path.name:
        app = "AAROGEN Vite"
    elif "-Evidence-" in path.name:
        app, ver, osname, arch = "AAROGEN Evidence", LABEL, "Any", "data"
    else:
        raise ValueError("Unknown artifact")
    if ver not in path.name and path.suffix not in (".pyz",) and ver != LABEL:
        raise ValueError("Version label mismatch")
    details = evidence[path.name]
    if details["sha256"] != sha(path):
        raise ValueError("Verification refers to a different artifact")
    return {
        "filename": path.name,
        "application": app,
        "version": ver,
        "build_number": build,
        "target_os": osname,
        "architecture": arch,
        "size_bytes": path.stat().st_size,
        "sha256": details["sha256"],
        "signing": signing,
        "timestamp_utc": datetime.fromtimestamp(
            path.stat().st_mtime, timezone.utc
        ).isoformat(),
        "verification": details["verification"],
        "limitations": details["limitations"],
    }


def build(folder, proof):
    evidence = json.loads(proof.read_text(encoding="utf-8-sig"))
    if set(evidence) != EXPECTED or {p.name for p in folder.iterdir()} != EXPECTED:
        raise ValueError("RELEASE-001 requires the exact approved test artifact list")
    for item in evidence.values():
        if any(
            not isinstance(item.get(k), str) or not item[k].strip()
            for k in ("verification", "limitations", "sha256")
        ):
            raise ValueError("Missing verification record")
    items = [describe(p, evidence) for p in sorted(folder.iterdir())]
    if not items or len(evidence) != len(items):
        raise ValueError("Incomplete inventory")
    directory = folder.parent
    data = {
        "milestone": LABEL,
        "production": "BLOCKED",
        "distribution": "TEST ONLY",
        "build_environment": platform.platform()
        + " · Python "
        + platform.python_version()
        + " · Node 24.19.0 · Rust 1.100.1 · Flutter 3.50.2 · Android Build Tools 36.0.0",
        "source_revision": revision(),
        "source_state": "Working tree with uncommitted changes. Bind to external source ZIP digest.",
        "artifact_directory": str(folder.resolve()),
        "artifacts": items,
    }
    manifest = directory / MANIFEST
    content = json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    manifest.write_text(content, encoding="utf8")
    (ROOT / "documentation" / MANIFEST).write_text(content, encoding="utf8")
    sums = "".join(
        row["sha256"] + "  packages/" + row["filename"] + "\n" for row in items
    )
    (directory / "SHA256SUMS.txt").write_text(
        sums + sha(manifest) + "  " + MANIFEST + "\n", encoding="ascii"
    )


def check(folder, *, complete=False):
    manifest = folder.parent / MANIFEST
    data = json.loads(manifest.read_text(encoding="utf8"))
    if data.get("production") != "BLOCKED" or data.get("distribution") != "TEST ONLY":
        raise ValueError("Unauthorized release label")
    rows = data["artifacts"]
    names = {p.name for p in folder.iterdir()}
    if complete and (names != EXPECTED or data.get("milestone") != LABEL):
        raise ValueError("Incomplete RELEASE-001 package set")
    if (
        not rows
        or len(rows) != len(names)
        or names != {row["filename"] for row in rows}
    ):
        raise ValueError("Package set differs")
    lines = []
    for row in rows:
        file = folder / row["filename"]
        inspect(file)
        if sha(file) != row["sha256"] or file.stat().st_size != row["size_bytes"]:
            raise ValueError("Digest or length mismatch")
        lines.append(row["sha256"] + "  packages/" + file.name)
    lines.append(sha(manifest) + "  " + MANIFEST)
    if (
        lines
        != (folder.parent / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    ):
        raise ValueError("Checksum inventory mismatch")
    print(len(rows), "packages verified. TEST ONLY. Production BLOCKED.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("packages", type=Path)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.evidence:
        build(args.packages, args.evidence)
    check(args.packages, complete=True)

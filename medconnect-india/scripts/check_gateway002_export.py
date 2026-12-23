"""TEST ONLY. Verify included sources, ZIP safety and high-confidence secret patterns locally."""
import argparse
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

from export_clean_source import permitted, _REVIEWED_CSV

REQUIRED = {
    "lab-gateway/aarogen_gateway/protocol.py", "lab-gateway/aarogen_gateway/simulator.py",
    "lab-gateway/aarogen_gateway/identity.py", "lab-gateway/aarogen_gateway/delivery.py",
    "lab-gateway/requirements-gateway002.lock", "lab-gateway/tests/test_gateway002.py",
    "backend/requirements-gateway002-test.txt", "backend/app/booking/gateway.py",
    "backend/app/booking/virtual_print.py", "backend/tests/gateway002_acceptance.py",
    "backend/alembic/versions/0029_gateway_002.py", "backend-nest/test/run_parity.py",
    "apps/desktop/src/main.tsx", "apps/desktop/src/operations.tsx", "apps/desktop/src-tauri/Cargo.lock",
    "apps/desktop/src-tauri/src/commands.rs", "apps/desktop/package-lock.json",
    "apps/android/pubspec.lock", "apps/android/lib/main.dart", "apps/android/test/gateway002_startup_test.dart",
    "scripts/package_gateway002.py", "frontend/e2e/desktop002.mjs", "frontend-vite/package-lock.json",
    "frontend/package-lock.json", "documentation/AAROGEN_DEVELOPMENT_CHECKPOINT.md",
}
SENSITIVE = re.compile(
    rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|"
    rb"\bAKIA[A-Z0-9]{16}\b|\bgh[pousr]_[a-zA-Z0-9]{36,}\b|"
    rb"\bgithub_pat_[a-zA-Z0-9_]{40,}\b|\bxox[baprs]-[a-zA-Z0-9-]{20,}\b|"
    rb"\bsk-(?:proj-)?[a-zA-Z0-9_-]{45,}\b"
)


def check(path):
    with ZipFile(path) as archive:
        if archive.testzip():
            raise ValueError("ZIP integrity error")
        names = set()
        findings = []
        for info in archive.infolist():
            p = PurePosixPath(info.filename)
            if p.suffix.lower() == ".csv":
                reviewed = {"medconnect-india/" + name.as_posix(): digest
                            for name, digest in _REVIEWED_CSV.items()}
                if (p.as_posix() not in reviewed or info.file_size > 1024 * 1024
                        or sha256(archive.read(info)).hexdigest() != reviewed[p.as_posix()]):
                    raise ValueError("Unreviewed spreadsheet in source export")
            if (p.is_absolute() or ".." in p.parts or "\\" in info.filename or ":" in info.filename
                    or p.parts[0] != "medconnect-india" or not permitted(Path(info.filename))):
                raise ValueError("Unexpected or unsafe member")
            name = str(p.relative_to("medconnect-india"))
            if name in names:
                raise ValueError("Duplicate source member")
            names.add(name)
            if SENSITIVE.search(archive.read(info)):
                findings.append(name)
        if findings:
            raise ValueError("Review suspected secrets before sharing. Files only " + repr(findings))
        missing = REQUIRED - names
        if missing:
            raise ValueError("Missing sources " + repr(sorted(missing)))
        if len([n for n in names if n.startswith("documentation/AAROGEN_GATEWAY_002_") and n.endswith(".md")]) < 21:
            raise ValueError("Gateway handover incomplete")
        if not any(n.startswith("apps/desktop/") and n.endswith("logo.png") for n in names):
            raise ValueError("Missing desktop branding")
        print("Local ZIP checks passed",len(names),"files",path.stat().st_size,"bytes")
    with path.open("rb") as stream:
        print("SHA-256",sha256(stream.read()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    check(cli.parse_args().archive)

"""Reproducible clean source-export script for AAROGEN (excludes secrets, DB dumps, logs, and caches)."""

import argparse
import os
import re
import zipfile
from pathlib import Path

EXCLUDE_DIRS = {
    ".git",
    "target",
    "WebView2",
    "EBWebView",
    "Crashpad",
    "User Data",
    "node_modules",
    ".next", ".next-bifix", "certs", "pg18_bifix", "cache_bifix",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "coverage",
    "test-results",
    "playwright-report",
    ".turbo",
    "%SystemDrive%",
    "pgdata",
    "pgdata_prod",
    "test_pgdata",
    "postgres_data",
    "logs",
    "data",
    ".dart_tool",
    ".gradle",
    ".idea",
    "generated",
    "Pods",
    "ephemeral",
    ".symlinks",
    ".plugin_symlinks",
    ".flutter-plugins-dependencies",
}

EXCLUDE_EXTS = {".pyc", ".pyo", ".pyd", ".log", ".dump", ".pgdump", ".sqlite", ".db", ".apk", ".aab"}
SECRET_KEY_EXTS = {".pem", ".key", ".p12", ".jks", ".keystore", ".pfx"}

_SKIP = {d.casefold() for d in EXCLUDE_DIRS} | {
    "pg_wal", "pg_xact", "pg_tblspc", ".cache", ".android", ".kotlin",
    "uploads", "backups", "medical_documents", "artifacts", "htmlcov", ".coverage",
    ".vite", "out", ".vs", ".vscode", "tmp", "tmpdb", "secrets", ".aws",
    "captures", "raw_captures", "analyzer_captures", "gateway_queue", "outbox",
    "print_spool", "spool", "credentials", "device_keys", "profiles", "appdata",
    "symbols", "split-debug-info", "obfuscation", "native-debug-symbols",
}
_PRIVATE = SECRET_KEY_EXTS | EXCLUDE_EXTS | {
    ".pyz", ".rdb", ".aof", ".crt", ".csr", ".cer", ".ca", ".hl7", ".astm", ".oru", ".mllp", ".pcap", ".pcapng", ".zpl", ".prn", ".spl", ".shd",
    ".dpapi", ".cred", ".sqlite3-wal", ".sqlite3-shm", ".sqlite3-journal", ".db-wal",
    ".db-shm", ".db-journal", ".sqlite-journal", ".sqlite-wal", ".sqlite-shm", ".wal",
    ".pdf", ".dicom", ".dcm", ".sqlite3", ".backup", ".bak", ".zip", ".gz",
    ".tar", ".7z", ".rar", ".zst", ".csv", ".tsbuildinfo", ".hprof", ".der",
    ".kdbx", ".p8", ".mobileprovision", ".class", ".logcat", ".dmp", ".tmp",
    ".symbols", ".sym", ".dsym", ".profraw",
    ".exe", ".dll", ".msi", ".msix", ".msm", ".cab", ".pdb", ".pvk", ".mdmp", ".wer", ".p7b",
}


def permitted(path: Path) -> bool:
    name = path.name.casefold()
    parts = [part.casefold() for part in path.parts]
    if "lab-gateway" in parts and not (name.endswith(".py") or name in {
        "requirements-gateway002.lock", "requirements.txt", "pyproject.toml", "readme.md", "license"
    }):
        return False
    if any(p.startswith(".next-") for p in parts) or name in {"dump.rdb", "appendonly.aof", "redis.conf"}:
        return False
    if any(p.endswith(".webview2") for p in parts) or "src-tauri/gen" in "/".join(parts):
        return False
    if re.search(r"(?:analyzer|gateway|device)[-_.]?(?:capture|raw|dump|token|key|credential|secret|private|identity)|(?:outbox|queue|buffer)[.](?:db|sqlite)",name):
        return False
    if name in {"mapping.txt", "seeds.txt", "dart-obfuscation-map.json"}:
        return False
    if any(part.casefold() in _SKIP or part.casefold().startswith("pgdata") for part in path.parts[:-1]):
        return False
    if re.search(r"service[-_]?account|firebase[-_]?adminsdk|(?:smtp|sms|twilio|fcm)[-_.]?(?:credential|secret|token|password|config)", name):
        return False
    if (name.startswith(".env") or name.endswith(".env")) and name != ".env.example":
        return False
    if name in {"local.properties", "key.properties", "google-services.json", "pg_version",
                "postmaster.pid", ".npmrc", ".pypirc", ".flutter-plugins-dependencies",
                "id_rsa", "id_ed25519", "credentials.json", "token.json"}:
        return False
    if name in _PRIVATE or any(ext.casefold() in _PRIVATE for ext in path.suffixes):
        return False
    return not (name.endswith(".sql") and re.search(r"dump|backup|snapshot_data", name))


def export_source(src_dir: Path, out_zip: Path) -> tuple[int, int]:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(src_dir):
            dirs[:] = sorted(d for d in dirs if d.casefold() not in _SKIP
                             and not d.casefold().startswith(("pgdata",".next-"))
                             and not (Path(root) / d).is_symlink()
                             and not getattr(Path(root) / d, "is_junction", lambda: False)()
                             and not (Path(root) / d / "PG_VERSION").exists())
            for name in sorted(files):
                full = Path(root) / name
                if full.is_symlink() or not permitted(full.relative_to(src_dir)) or full.resolve()==out_zip.resolve():
                    continue
                if full.suffix.lower()==".json" and re.search(
                    rb'"type"\s*:\s*"service_account"|"private_key"\s*:\s*"-----BEGIN', full.read_bytes()
                ):
                    continue
                if full.stat().st_size > 5 * 1024 * 1024 and "assets" not in full.parts:
                    continue
                with full.open("rb") as stream:
                    header = stream.read(4096)
                if header.startswith((b"SQLite format 3\x00", b"MZ", b"%PDF-", b"PGDMP")) or re.search(rb"(?m)^-- PostgreSQL database dump", header):
                    continue
                if re.search(rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----", header):
                    continue
                zf.write(full, full.relative_to(src_dir.parent))
                count += 1

    with zipfile.ZipFile(out_zip, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP integrity check failed on entry: {bad}")
        if any(not permitted(Path(name)) for name in zf.namelist()):
            raise RuntimeError("Unexpected private or generated entry")
        total_entries = len(zf.infolist())
    return count, total_entries


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    default_out = repo_root.parent / "aarogen-clean-source-export.zip"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=default_out)
    args = parser.parse_args()
    count, total_entries = export_source(repo_root, args.out.resolve())
    size_mb = args.out.resolve().stat().st_size / (1024 * 1024)
    print(f"Exported {count} files ({total_entries} central-directory entries), {size_mb:.2f} MB -> {args.out.resolve()}")
    print("ZIP testzip() integrity check: PASS")


if __name__ == "__main__":
    main()

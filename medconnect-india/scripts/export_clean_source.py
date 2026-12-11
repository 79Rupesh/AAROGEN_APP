"""Reproducible clean source-export script for AAROGEN (excludes secrets, DB dumps, logs, and caches)."""

import argparse
import os
import zipfile
from pathlib import Path

EXCLUDE_DIRS = {
    ".git",
    "node_modules",
    ".next",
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
    "postgres_data",
    "logs",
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

EXCLUDE_FILES = {".env", ".env.local", ".env.production", ".env.staging", ".env.development"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".pyd", ".log", ".dump", ".pgdump", ".sqlite", ".db", ".apk", ".aab"}
SECRET_KEY_EXTS = {".pem", ".key", ".p12", ".jks", ".keystore", ".pfx"}


def export_source(src_dir: Path, out_zip: Path) -> tuple[int, int]:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(src_dir):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
            for name in sorted(files):
                if name in EXCLUDE_FILES or name.startswith(".env.") and name != ".env.example":
                    continue
                suffix = Path(name).suffix.lower()
                if suffix in EXCLUDE_EXTS:
                    continue
                full = Path(root) / name
                rel_parts = full.relative_to(src_dir).parts
                if suffix in SECRET_KEY_EXTS and "tests" not in rel_parts:
                    continue
                if full.stat().st_size > 5 * 1024 * 1024:
                    continue
                zf.write(full, full.relative_to(src_dir.parent))
                count += 1

    with zipfile.ZipFile(out_zip, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP integrity check failed on entry: {bad}")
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

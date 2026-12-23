"""Prepare an isolated Next build and package runtime-only outputs without workspace configuration."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def prepare(dest):
    src = ROOT / "frontend"
    dest.mkdir(parents=True, exist_ok=False)
    for name in (
        "src",
        "public",
        "package.json",
        "package-lock.json",
        "tsconfig.json",
        "next.config.mjs",
        "postcss.config.mjs",
        "tailwind.config.ts",
        "test_keystore_crypto.mjs",
        "next-env.d.ts",
        ".eslintrc.json",
        "eslint.config.mjs",
    ):
        p = src / name
        if p.is_dir():
            shutil.copytree(p, dest / name)
        elif p.is_file():
            shutil.copyfile(p, dest / name)
    if any(dest.glob(".env*")):
        raise ValueError("Do not import local settings")


def package(root, app, target):
    if app == "next":
        dest = root / "standalone"
        if not (dest / "server.js").is_file():
            raise FileNotFoundError("Standalone entrypoint unavailable")
        cfg = json.loads((root / "routes-manifest.json").read_text())
        if "http://backend:8000/api/v1/" not in json.dumps(cfg["rewrites"]):
            raise ValueError("Review internal upstream")
        if not (dest / ".next/static").exists():
            shutil.copytree(root / "static", dest / ".next/static")
        if not (dest / "public").exists():
            shutil.copytree(root.parent / "public", dest / "public")
    else:
        dest = root
        if not (root / "index.html").exists():
            raise FileNotFoundError("Missing portal entrypoint")
    digest = hashlib.sha256()
    with ZipFile(target, "x", compression=ZIP_DEFLATED, compresslevel=6) as out:
        for f in sorted(dest.rglob("*")):
            if f.is_symlink() or getattr(f, "is_junction", lambda: False)():
                raise ValueError("Unexpected redirected asset")
            if not f.is_file():
                continue
            path = f.relative_to(dest)
            name = path.as_posix()
            if (
                any(v in path.parts for v in (".git", "cache", "test-results"))
                and "node_modules" not in path.parts
            ):
                continue
            if (
                f.name.startswith(".env")
                or f.name in (".npmrc", "local.properties")
                or f.suffix
                in {
                    ".pem",
                    ".jks",
                    ".p12",
                    ".pfx",
                    ".key",
                    ".log",
                    ".db",
                    ".sqlite",
                    ".dump",
                }
            ):
                raise ValueError("Unexpected sensitive file in web output")
            public = app == "vite" or name.startswith((".next/static/", "public/"))
            if f.suffix == ".map":
                if public:
                    raise ValueError("Public source map " + name)
                continue
            if public and f.suffix in (".js", ".html", ".css", ".json"):
                content = f.read_bytes()
                for marker in (
                    b"-----BEGIN PRIVATE KEY",
                    b"postgresql+psycopg://",
                    b"postgresql://",
                    b"127.0.0.1:8000",
                    b"localhost:8000",
                    b"sourceMappingURL=data:",
                ):
                    if marker in content:
                        raise ValueError("Unexpected public bundle marker in " + name)
            out.write(f, name)
    with ZipFile(target) as z:
        assert z.testzip() is None
        print(app, len(z.namelist()), "runtime files. Archive CRC verified.")
    with target.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256")
    print(target.name, target.stat().st_size, digest.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "next", "vite"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("archive", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.directory)
    else:
        package(args.directory, args.action, args.archive)

"""Encrypted recovery archive for PostgreSQL and immutable legacy report payloads.

Use libpq PGHOST, PGDATABASE, PGUSER and a protected PGPASSFILE. Place PostgreSQL
client tools on PATH. AAROGEN_BACKUP_KEY must be an independently stored base64
32-byte key. Restore requires a new empty database and an empty report folder.
"""

import argparse
import base64
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import psycopg

MAGIC = b"AAROGEN-BACKUP-1\\n"
CHUNK = 1024 * 1024


def transfer(source, target, cipher, size):
    while size:
        chunk = source.read(min(CHUNK, size))
        if not chunk:
            raise ValueError("Incomplete archive")
        target.write(cipher.update(chunk))
        size -= len(chunk)
    target.write(cipher.finalize())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["backup", "restore"])
    parser.add_argument("archive", type=Path)
    parser.add_argument("--reports", type=Path, required=True)
    args = parser.parse_args()
    if not os.environ.get("PGDATABASE"):
        parser.error("Set PGDATABASE explicitly")
    key = base64.b64decode(os.environ["AAROGEN_BACKUP_KEY"], validate=True)
    if len(key) != 32:
        parser.error("Expected a base64-encoded 32-byte backup key")
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        package = temp / "records.zip"
        dump = temp / "db.dump"
        if args.action == "backup":
            if not args.reports.is_dir():
                parser.error("Specify the existing encrypted report directory")
            subprocess.run(
                ["pg_dump", "--format=custom", "--file", str(dump)], check=True
            )
            with zipfile.ZipFile(package, "w", allowZip64=True) as z:
                z.write(dump, "db.dump")
                for f in args.reports.glob("*.json"):
                    if f.is_file() and not f.is_symlink():
                        z.write(f, "reports/" + f.name)
            nonce = os.urandom(12)
            cipher = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
            cipher.authenticate_additional_data(MAGIC)
            # Use an exclusive name. A partial file is rejected by GCM authentication.
            with args.archive.open("xb") as out, package.open("rb") as src:
                out.write(MAGIC + nonce)
                transfer(src, out, cipher, package.stat().st_size)
                out.write(cipher.tag)
            return
        if args.reports.exists() and any(args.reports.iterdir()):
            parser.error("Restore requires an empty report directory")
        with psycopg.connect("") as db:
            if db.execute(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema NOT IN ('information_schema','pg_catalog')"
            ).fetchone()[0]:
                parser.error("Restore requires an empty database")
        with args.archive.open("rb") as src, package.open("xb") as out:
            if src.read(len(MAGIC)) != MAGIC:
                raise ValueError("Unknown archive")
            nonce = src.read(12)
            start = src.tell()
            src.seek(-16, 2)
            length = src.tell() - start
            if length < 0:
                raise ValueError("Invalid archive")
            cipher = Cipher(
                algorithms.AES(key), modes.GCM(nonce, src.read(16))
            ).decryptor()
            cipher.authenticate_additional_data(MAGIC)
            src.seek(start)
            transfer(src, out, cipher, length)
        with zipfile.ZipFile(package) as z:
            with z.open("db.dump") as src, dump.open("xb") as out:
                shutil.copyfileobj(src, out)
            staged = temp / "reports"
            staged.mkdir()
            for name in z.namelist():
                if name == "db.dump":
                    continue
                filename = Path(name).name
                if (
                    name != "reports/" + filename
                    or not filename.endswith(".json")
                    or ":" in filename
                ):
                    raise ValueError("Invalid report archive path")
                with z.open(name) as src, (staged / filename).open("xb") as out:
                    shutil.copyfileobj(src, out)
            args.reports.mkdir(parents=True, exist_ok=True)
            for f in staged.iterdir():
                with f.open("rb") as src, (args.reports / f.name).open("xb") as out:
                    shutil.copyfileobj(src, out)
            subprocess.run(
                [
                    "pg_restore",
                    "--exit-on-error",
                    "--single-transaction",
                    "--dbname",
                    os.environ["PGDATABASE"],
                    str(dump),
                ],
                check=True,
            )


if __name__ == "__main__":
    main()

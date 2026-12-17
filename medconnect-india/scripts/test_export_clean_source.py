"""TEST ONLY. Exercise the archive boundaries without touching a live database."""
import tempfile
import unittest
import zipfile
from pathlib import Path

from export_clean_source import export_source, permitted


class CleanSource(unittest.TestCase):
    def test_desktop_sources(self):
        self.assertTrue(permitted(Path("lab-gateway/requirements-gateway002.lock")))
        self.assertTrue(permitted(Path("lab-gateway/aarogen_gateway/simulator.py")))
        for path in ("Cargo.lock", "src/lib.rs", "package-lock.json", "src-tauri/icons/icon.ico",
                     "src-tauri/capabilities/main.json", "logo.png"):
            self.assertTrue(permitted(Path("apps/desktop") / path))

    def test_private_paths(self):
        for entry in (
            "lab-gateway/serial-session.raw", "lab-gateway/credentials.txt", "lab-gateway/incoming.json",
            "lab-gateway/outbox.sqlite3-wal","queue.db-journal","agent.sqlite-shm","GATEWAY-KEY.json",
            "captures/trace.txt","test.hl7","raw.astm","trace.pcapng","print_spool/sample.txt",
            "gateway_queue/g2","device.identity","label.zpl","state.dpapi","AppData/Local/History",
            "apps/desktop/src-tauri/target/debug/x", "app.exe.WebView2/profile", "EBWebView/Auth",
            "apps/desktop/src-tauri/gen/schemas/acl.json", "local.PFX", "key.pvk", "app.pdb",
            "setup.EXE", "binary.dll", "app.msi", "app.msix", "Crashpad/dump", "file.mdmp",
            "frontend/.next-bifix/trace","frontend/.next-custom/manifest.json","certs/chain.bin",
            "redis.conf","dump.rdb","log.aof","server.crt","server.csr","tls-private.key",
            "backend/.env.local", ".env.dev", "prod.env", "secret.pem", "key.properties",
            "debug.keystore", ".env", "key.jks", "ID_ED25519", "report.PDF", "doc.dcm",
            "data/1", "logs/file", "output.log.1", "build/app.apk", "pgdata-5/base/1",
            "backup.sql", "file.dump", "db.sqlite3", ".gradle/cache", ".dart_tool/config",
            "uploads/12.png", ".git/config", "temporary.zip", "app.apk", "pg_wal/block",
            "app.arm64.symbols", "r8/mapping.txt", "split-debug-info/trace", "dart-obfuscation-map.json",
            "google-services.json", "abc-firebase-adminsdk-1.json", "smtp_credentials.yaml", "serviceAccount.json",
        ):
            with self.subTest(path=entry):
                self.assertFalse(permitted(Path(entry)))

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            keep = ("backend/alembic/versions/migration.py", "app.dart", "pubspec.lock",
                    "package-lock.json", "assets/mark.png", "schema.sql", ".env.example")
            for name in (*keep, "random-db/PG_VERSION", "random-db/base/1", "log.log",
                         "secret.key", ".env", "data/db", "uploads/scan.png", "file.PDF"):
                path = root / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_text("TEST ONLY")
            (root / "private").write_bytes(b"-----BEGIN " + bytes([80]) + b"RIVATE KEY-----")
            (root / "blob").write_bytes(b"PGDMP test")
            (root / "unknown").write_bytes(b"SQLite format 3\x00")
            (root / "unknown-print").write_bytes(b"%PDF-1.4")
            (root / "renamed").write_bytes(b"MZ TEST ONLY")
            (root / "plain.json").write_text('{"type": "service_account"}')
            (root / "test.sql").write_bytes(b"-- PostgreSQL " + bytes([100]) + b"atabase dump")
            dest = root / "result.zip"
            self.assertEqual(export_source(root, dest), (len(keep), len(keep)))
            with zipfile.ZipFile(dest) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(set(archive.namelist()), {"source/" + name for name in keep})


if __name__ == "__main__":
    unittest.main()

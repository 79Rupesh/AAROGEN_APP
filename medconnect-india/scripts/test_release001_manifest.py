"""Local integrity negative cases. No downloaded fixtures or external signing material."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
import json
from release001_manifest import inspect, sha, check, MANIFEST


class ReleaseIntegrity(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "packages"
        self.folder.mkdir()
        self.file = self.folder / "AAROGEN-TEST-ONLY-Vite-0.1.0.zip"
        with ZipFile(self.file, "w") as archive:
            archive.writestr("index.html", "TEST ONLY")
        manifest = self.folder.parent / MANIFEST
        manifest.write_text(
            json.dumps(
                {
                    "production": "BLOCKED",
                    "distribution": "TEST ONLY",
                    "artifacts": [
                        dict(
                            filename=self.file.name,
                            sha256=sha(self.file),
                            size_bytes=self.file.stat().st_size,
                        )
                    ],
                }
            )
        )
        (self.folder.parent / "SHA256SUMS.txt").write_text(
            f"{sha(self.file)}  packages/{self.file.name}\n{sha(manifest)}  {MANIFEST}\n"
        )

    def test_valid(self):
        check(self.folder)

    def test_partial_set_cannot_pass_release(self):
        with self.assertRaisesRegex(ValueError, "Incomplete RELEASE-001"):
            check(self.folder, complete=True)

    def test_single_abi_cannot_pass_universal_validation(self):
        apk = self.folder / "AAROGEN-TEST-ONLY.apk"
        with ZipFile(apk, "w") as archive:
            archive.writestr("lib/x86_64/libflutter.so", "TEST ONLY")
        with self.assertRaisesRegex(ValueError, "ABI"):
            inspect(apk)

    def test_tampered_file(self):
        self.file.write_bytes(self.file.read_bytes() + b"unexpected")
        with self.assertRaises(ValueError):
            check(self.folder)

    def test_unlisted_package(self):
        (self.folder / "extra").write_text("TEST ONLY")
        with self.assertRaises(ValueError):
            check(self.folder)

    def test_removal(self):
        self.file.rename(self.folder.parent / "relocated")
        with self.assertRaises(ValueError):
            check(self.folder)

    def test_unsafe_members(self):
        for member in (
            "../outside",
            "root.pem",
            "server.key",
            "private.p12",
            "app.keystore",
            ".env",
            "conf/.env.local",
            "google-services.json",
            "etc/.npmrc",
        ):
            with ZipFile(self.file, "w") as archive:
                archive.writestr(member, "TEST ONLY")
            with self.assertRaises(ValueError):
                inspect(self.file)


if __name__ == "__main__":
    unittest.main()

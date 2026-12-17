"""SECURITY-001: Defense-in-depth headers, production guards, Argon2id rehash, and clean export tests."""

import sys
import zipfile
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.security import hash_password, password_needs_rehash, verify_password
from app.main import create_application

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import export_clean_source  # noqa: E402


@pytest.mark.asyncio
async def test_fastapi_security_headers_and_no_store():
    app = create_application()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        res = await client.get("/api/v1/openapi.json")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert res.headers.get("permissions-policy") == "geolocation=(), microphone=(), camera=()"
    assert res.headers.get("cache-control") == "no-store"


def test_argon2id_hashing_and_rehash_helper():
    pw = "Strong-Aarogen-Test-Pass!99"
    hashed = hash_password(pw)
    assert hashed.startswith("$argon2id$")
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False
    assert password_needs_rehash(hashed) is False
    assert password_needs_rehash("invalid-hash") is False


def test_production_settings_guards_reject_wildcards_and_defaults():
    with pytest.raises(ValueError, match="ALLOWED_HOSTS"):
        Settings(
            ENVIRONMENT="production",
            ALLOWED_HOSTS=["*"],
            SECRET_KEY="A" * 40,
            OTP_PEPPER="B" * 40,
            SMS_PROVIDER="twilio",
            TWILIO_ACCOUNT_SID="AC123",
            TWILIO_AUTH_TOKEN="tok123",
            TWILIO_FROM_NUMBER="+15550000000",
        )


def test_clean_source_export_excludes_secrets_pgdata_keys_and_apks(tmp_path):
    fake_repo = tmp_path / "medconnect-india"
    (fake_repo / "backend").mkdir(parents=True)
    (fake_repo / "backend" / "app.py").write_text("print('ok')\n", encoding="utf-8")
    (fake_repo / ".env").write_text("SECRET_KEY=real-secret\n", encoding="utf-8")
    (fake_repo / ".env.example").write_text("SECRET_KEY=change-me\n", encoding="utf-8")
    (fake_repo / "infrastructure" / "test_pgdata").mkdir(parents=True)
    (fake_repo / "infrastructure" / "test_pgdata" / "PG_VERSION").write_text("18\n", encoding="utf-8")
    (fake_repo / "private.key").write_text("PRIVATE KEY\n", encoding="utf-8")
    (fake_repo / "app.apk").write_bytes(b"PK\x03\x04")
    (fake_repo / "debug.log").write_text("token=abc\n", encoding="utf-8")

    out_zip = tmp_path / "export.zip"
    count, total = export_clean_source.export_source(fake_repo, out_zip)
    assert count == 2 and total == 2
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
    assert "medconnect-india/backend/app.py" in names
    assert "medconnect-india/.env.example" in names
    assert "medconnect-india/.env" not in names
    assert "medconnect-india/private.key" not in names
    assert "medconnect-india/app.apk" not in names
    assert "medconnect-india/debug.log" not in names
    assert not any("test_pgdata" in n for n in names)

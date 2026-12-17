"""PROVIDER-001: Secure External Provider Configuration, Email, Callback, Monitoring & Fail-Closed Tests."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
import uuid
from unittest.mock import MagicMock

import pytest
from httpx import AsyncClient

from app.core.config import Settings, settings
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.user import User
from app.phr.kms import ManagedKMS, TenantKeys
from app.phr.object_store import https_endpoint
from app.phr.scanning import Verdict, scan
from app.services.provider_callbacks import CallbackReplayGuard, ProviderCallbackPayload
from app.services.reset_mail import send_reset_code_checked, validate_email_recipient
from session_helpers import issue_test_token


def _prod_base() -> dict:
    return dict(
        ENVIRONMENT="production",
        DEBUG=False,
        SECRET_KEY="a" * 40,
        OTP_PEPPER="b" * 40,
        SMS_PROVIDER="twilio",
        TWILIO_ACCOUNT_SID="AC" + "0" * 32,
        TWILIO_AUTH_TOKEN="t" * 32,
        TWILIO_FROM_NUMBER="+15550000000",
        ALLOWED_HOSTS=["api.aarogen.example"],
    )


def test_provider_config_rejects_incomplete_or_insecure_live_settings():
    with pytest.raises(ValueError, match="SMTP"):
        Settings(**_prod_base(), EMAIL_PROVIDER="smtp", SMTP_HOST="", SMTP_FROM="")
    with pytest.raises(ValueError, match="FCM"):
        Settings(**_prod_base(), FCM_PROVIDER="fcm_v1", FCM_PROJECT_ID="")
    with pytest.raises(ValueError, match="S3"):
        Settings(**_prod_base(), OBJECT_STORAGE_PROVIDER="s3", S3_ENDPOINT_URL="http://insecure.local", S3_BUCKET="b")
    with pytest.raises(ValueError, match="KMS"):
        Settings(**_prod_base(), KMS_PROVIDER="aws_kms", KMS_ENDPOINT_URL="http://kms.local")
    with pytest.raises(ValueError, match="malware"):
        Settings(**_prod_base(), MALWARE_SCANNER_PROVIDER="cloud_verdict", CLOUD_SCANNER_ENDPOINT="http://scan.local")


def test_smtp_header_injection_and_production_mock_rejection(monkeypatch, caplog):
    for bad in ("user@example.com\r\nBcc: evil@example.com", "user@example.com\nSubject: x", "bad\x00@example.com", "not-an-email"):
        with pytest.raises(ValueError):
            validate_email_recipient(bad)

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "mock")
    monkeypatch.setattr(settings, "SMTP_HOST", "")
    with pytest.raises(RuntimeError, match="prohibited"):
        send_reset_code_checked("patient@example.in", "123456")

    # Failure handling in SMTP mode without leaking secrets
    monkeypatch.setattr(settings, "ENVIRONMENT", "testing")
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "smtp")
    monkeypatch.setattr(settings, "SMTP_HOST", "127.0.0.1")
    monkeypatch.setattr(settings, "SMTP_PORT", 59998)
    monkeypatch.setattr(settings, "SMTP_FROM", "noreply@aarogen.example")
    res = send_reset_code_checked("patient@example.in", "SECRET_RESET_CODE_999")
    assert res.accepted is False
    assert res.error_code == "SMTP_DELIVERY_FAILED"
    assert "SECRET_RESET_CODE_999" not in caplog.text


def test_provider_callback_hmac_freshness_and_replay_protection():
    guard = CallbackReplayGuard()
    secret = secrets.token_bytes(32)
    now = 1_765_000_000
    provider_id = f"TEST_ONLY_{uuid.uuid4().hex[:16]}"
    nonce = secrets.token_hex(12)
    status_val = "DELIVERED"
    sig = hmac.new(secret, f"{now}.{nonce}.{provider_id}.{status_val}".encode("utf-8"), hashlib.sha256).hexdigest()

    valid = ProviderCallbackPayload(
        provider_id=provider_id,
        status=status_val,
        epoch=now,
        nonce=nonce,
        signature=sig,
    )
    ok, reason = guard.check_and_record(valid, secret, now_epoch=now + 5)
    assert ok is True and reason == "VERIFIED"

    # Replay of same nonce/provider_id must be rejected
    replay_ok, replay_reason = guard.check_and_record(valid, secret, now_epoch=now + 6)
    assert replay_ok is False and replay_reason == "REPLAY_DETECTED"

    # Expired callback rejected
    exp_ok, exp_reason = guard.check_and_record(valid, secret, now_epoch=now + 300)
    assert exp_ok is False and exp_reason == "CALLBACK_EXPIRED"

    # Tampered signature rejected
    tampered = valid.model_copy(update={"signature": "0" * 64})
    tam_ok, tam_reason = guard.check_and_record(tampered, secret, now_epoch=now + 5)
    assert tam_ok is False and tam_reason == "SIGNATURE_MISMATCH"


def test_scanner_and_kms_fail_closed():
    assert scan(None, b"%PDF-1.4 synthetic") == Verdict.UNAVAILABLE

    def exploding_scanner(_data: bytes) -> Verdict:
        raise TimeoutError("scanner offline")

    assert scan(exploding_scanner, b"%PDF-1.4 synthetic") == Verdict.UNAVAILABLE

    with pytest.raises(ValueError, match="HTTPS"):
        https_endpoint("http://s3.insecure.local")

    tenant = uuid.uuid4()
    kms_client = MagicMock()
    kms_client.meta.endpoint_url = "https://kms.example.invalid"
    kms_client.decrypt.return_value = {"KeyId": "wrong-key-id", "Plaintext": b"x" * 32}
    kms = ManagedKMS(kms_client, {tenant: TenantKeys(current=1, versions={1: "arn:aws:kms:ap-south-1:123:key/abc"})})
    with pytest.raises(ValueError, match="Invalid data key"):
        kms.unwrap(tenant, "doc-1", {"v": 1, "blob": "AAAA"})


@pytest.mark.asyncio
async def test_provider_status_endpoint_requires_lab_admin_and_redacts_secrets(client: AsyncClient, monkeypatch):
    # Unauthenticated denied
    assert (await client.get("/api/v1/providers/status")).status_code == 401

    monkeypatch.setattr(settings, "TWILIO_AUTH_TOKEN", "SUPER_SECRET_TWILIO_TOKEN_DO_NOT_EXPOSE")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "SUPER_SECRET_SMTP_PASS_DO_NOT_EXPOSE")

    async with AsyncSessionLocal() as session:
        async with session.begin():
            patient_user = User(
                email=f"prov_pat_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Non Admin User",
                is_active=True,
            )
            admin_user = User(
                email=f"prov_adm_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Lab Admin User",
                is_active=True,
            )
            lab = Laboratory(
                name="Provider Test Lab",
                code=f"PRV{uuid.uuid4().hex[:6]}",
                license_number=f"LIC-{uuid.uuid4().hex[:8]}",
                is_active=True,
            )
            session.add_all([patient_user, admin_user, lab])
            await session.flush()
            session.add(
                LaboratoryMembership(
                    user_id=admin_user.id,
                    laboratory_id=lab.id,
                    role=LaboratoryRole.LAB_ADMIN,
                    is_active=True,
                )
            )
        pat_token = await issue_test_token(subject=str(patient_user.id))
        adm_token = await issue_test_token(subject=str(admin_user.id))

    # Non-admin denied
    non_admin = await client.get("/api/v1/providers/status", headers={"Authorization": f"Bearer {pat_token}"})
    assert non_admin.status_code == 403

    # Active LAB_ADMIN allowed, zero secrets in payload
    admin_res = await client.get("/api/v1/providers/status", headers={"Authorization": f"Bearer {adm_token}"})
    assert admin_res.status_code == 200
    text_body = admin_res.text
    assert "SUPER_SECRET_TWILIO_TOKEN_DO_NOT_EXPOSE" not in text_body
    assert "SUPER_SECRET_SMTP_PASS_DO_NOT_EXPOSE" not in text_body
    data = admin_res.json()
    categories = {p["category"] for p in data["providers"]}
    assert categories == {"fcm", "sms_otp", "smtp", "object_storage", "kms", "malware_scanning"}

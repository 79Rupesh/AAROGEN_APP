"""PROVIDER-CLOSURE-001: Deterministic contract, failure-mode, and security tests (mocked external HTTP)."""

from __future__ import annotations

import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import hashlib
import hmac
import json
from types import SimpleNamespace
import uuid

import httpx
import pytest

from app.core.config import settings
from app.phr.object_store import PrivateS3Store
from app.phr.scanning import Verdict, quarantine_and_scan_upload
from app.services.finance_gateway import SyntheticPaymentGateway
from app.services.notifications import FcmHttpTransport, payload as notice_payload
from app.services.otp_service import (
    TwilioSMSProvider,
    map_twilio_status,
    verify_twilio_webhook_signature,
)
from app.services.provider_contracts import (
    DeliveryStatus,
    ProviderMode,
    RetryClass,
    validate_provider_environment,
)
from app.services.provider_registry import get_provider_status_summary
from app.services.reset_mail import send_reset_code_result


def _rsa_private_key_pem() -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")


def test_validate_provider_environment_blocks_synthetic_and_missing_credentials():
    prod_syn = SimpleNamespace(
        ENVIRONMENT="production",
        FCM_PROVIDER="synthetic",
        SMS_PROVIDER="twilio",
        EMAIL_PROVIDER="smtp",
        OBJECT_STORAGE_PROVIDER="s3",
        KMS_PROVIDER="aws_kms",
        MALWARE_SCANNER_PROVIDER="clamav",
    )
    with pytest.raises(RuntimeError, match="prohibited in production"):
        validate_provider_environment(prod_syn)

    live_missing = SimpleNamespace(
        ENVIRONMENT="staging",
        FCM_PROVIDER="fcm_v1",
        FCM_PROJECT_ID="",
        SMS_PROVIDER="mock",
        EMAIL_PROVIDER="mock",
        OBJECT_STORAGE_PROVIDER="local",
        KMS_PROVIDER="local_test",
        MALWARE_SCANNER_PROVIDER="disabled",
    )
    with pytest.raises(RuntimeError, match="FCM_PROJECT_ID"):
        validate_provider_environment(live_missing)


def test_fcm_http_v1_mocked_oauth_refresh_and_error_classification():
    pem = _rsa_private_key_pem()
    sa = {"client_email": "fcm-test@example.iam.gserviceaccount.com", "private_key": pem}
    calls: list[str] = []
    send_attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if str(request.url) == "https://oauth2.googleapis.com/token":
            return httpx.Response(200, json={"access_token": f"tok-{len(calls)}", "expires_in": 3600})
        send_attempts["count"] += 1
        # First call returns 401 -> triggers token refresh + retry -> 200
        if send_attempts["count"] == 1:
            return httpx.Response(401, json={"error": {"status": "UNAUTHENTICATED"}})
        if send_attempts["count"] == 2:
            body = json.loads(request.content.decode("utf-8"))
            assert "patient" not in json.dumps(body).lower()
            assert body["message"]["token"] == "dev-token-1"
            return httpx.Response(200, json={"name": "projects/p1/messages/msg_12345"})
        if send_attempts["count"] == 3:
            return httpx.Response(404, json={"error": {"status": "NOT_FOUND"}})
        return httpx.Response(503, json={"error": {"status": "UNAVAILABLE"}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    transport = FcmHttpTransport(
        project_id="p1",
        mode=ProviderMode.SANDBOX,
        service_account=sa,
        http_client=client,
    )
    ref_id = uuid.uuid4()
    body = notice_payload(ref_id, "en")

    ok = transport.submit_with_token(device_token="dev-token-1", payload=body, idempotency=uuid.uuid4())
    assert ok.state == "PROVIDER_ACCEPTED" and ok.provider_id == "msg_12345"

    inv = transport.submit_with_token(device_token="dev-token-dead", payload=body, idempotency=uuid.uuid4())
    assert inv.state == "INVALID_DEVICE"

    outage = transport.submit_with_token(device_token="dev-token-1", payload=body, idempotency=uuid.uuid4())
    assert outage.state == "FAILED"


@pytest.mark.asyncio
async def test_twilio_sms_mocked_http_retry_and_signature_verification(monkeypatch):
    monkeypatch.setattr(settings, "TWILIO_ACCOUNT_SID", "AC_TEST_12345")
    monkeypatch.setattr(settings, "TWILIO_AUTH_TOKEN", "test_auth_token_secret")
    monkeypatch.setattr(settings, "TWILIO_FROM_NUMBER", "+15550001111")

    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] == 1:
            return httpx.Response(429, json={"message": "Rate limit"})
        return httpx.Response(201, json={"sid": "SM999888", "status": "queued"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_client:
        provider = TwilioSMSProvider(transport_client=mock_client)
        res = await provider.send_otp_result("+919876543210", "123456", "LOGIN")
        assert res.status == DeliveryStatus.PROVIDER_ACCEPTED
        assert res.provider_ref == "SM999888"

    assert map_twilio_status("delivered") == DeliveryStatus.DELIVERED
    assert map_twilio_status("undelivered") == DeliveryStatus.FAILED

    url = "https://example.test/webhooks/twilio"
    params = {"MessageSid": "SM999888", "MessageStatus": "delivered"}
    canonical = url + "".join(f"{k}{params[k]}" for k in sorted(params))
    sig = base64.b64encode(
        hmac.new(b"test_auth_token_secret", canonical.encode("utf-8"), hashlib.sha1).digest()
    ).decode("ascii")
    assert verify_twilio_webhook_signature(url, params, sig, "test_auth_token_secret") is True
    assert verify_twilio_webhook_signature(url, params, "bad", "test_auth_token_secret") is False


def test_smtp_header_injection_rejected_and_starttls_mocked(monkeypatch):
    with pytest.raises(ValueError):
        send_reset_code_result("victim@example.in\r\nBcc: evil@example.in", "123456")

    sent = {"starttls": False, "logged_in": False, "sent": False}

    class FakeSMTP:
        def __init__(self, host, port, timeout=10):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def ehlo(self):
            pass

        def starttls(self, context=None):
            sent["starttls"] = True

        def login(self, u, p):
            sent["logged_in"] = True

        def send_message(self, msg):
            sent["sent"] = True

    import smtplib

    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "smtp")
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(settings, "SMTP_PORT", 587)
    monkeypatch.setattr(settings, "SMTP_FROM", "noreply@example.test")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "u")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "p")
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)

    res = send_reset_code_result("patient@example.in", "654321")
    assert res.status == DeliveryStatus.PROVIDER_ACCEPTED
    assert sent == {"starttls": True, "logged_in": True, "sent": True}


def test_s3_presigned_url_bounds_and_scanner_quarantine(monkeypatch):
    tenant = uuid.uuid4()

    class FakeS3Client:
        meta = SimpleNamespace(endpoint_url="https://s3.private.test")

        def get_public_access_block(self, Bucket):
            return {
                "PublicAccessBlockConfiguration": {
                    "BlockPublicAcls": True,
                    "IgnorePublicAcls": True,
                    "BlockPublicPolicy": True,
                    "RestrictPublicBuckets": True,
                }
            }

        def get_bucket_policy_status(self, Bucket):
            return {"PolicyStatus": {"IsPublic": False}}

        def get_bucket_ownership_controls(self, Bucket):
            return {"OwnershipControls": {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]}}

        def get_bucket_policy(self, Bucket):
            return {
                "Policy": json.dumps(
                    {
                        "Statement": [
                            {
                                "Effect": "Deny",
                                "Principal": "*",
                                "Action": "s3:*",
                                "Resource": [f"arn:aws:s3:::{Bucket}", f"arn:aws:s3:::{Bucket}/*"],
                                "Condition": {"Bool": {"aws:SecureTransport": "false"}},
                            }
                        ]
                    }
                )
            }

        def get_bucket_versioning(self, Bucket):
            return {"Status": "Enabled"}

        def get_bucket_lifecycle_configuration(self, Bucket):
            return {
                "Rules": [
                    {
                        "Status": "Enabled",
                        "Filter": {"Prefix": "vault2/"},
                        "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 3},
                    }
                ]
            }

        def generate_presigned_url(self, op, Params, ExpiresIn):
            return f"https://s3.private.test/{Params['Bucket']}/{Params['Key']}?X-Amz-Expires={ExpiresIn}"

    store = PrivateS3Store(FakeS3Client(), "aarogen-vault-private", tenant)
    from app.phr.object_store import namespace

    key = f"vault2/{namespace(tenant)}/{'a' * 48}"
    url = store.presigned_read_url(key, ttl_seconds=120)
    assert url.startswith("https://")
    with pytest.raises(ValueError):
        store.presigned_read_url(key, ttl_seconds=600)

    # Unscanned upload is NEVER marked CLEAN
    v_unscanned, reason = quarantine_and_scan_upload("application/pdf", b"%PDF-1.4\n", None)
    assert v_unscanned == Verdict.UNAVAILABLE or reason == "INVALID_DOCUMENT_STRUCTURE"
    assert v_unscanned != Verdict.CLEAN


def test_payment_lookup_and_provider_readiness_never_claim_live():
    gw = SyntheticPaymentGateway()
    res = gw.lookup_refund_status(provider_refund_ref="syn_rfnd_123", amount_minor=1000, observed_status="UNCERTAIN")
    assert res.status == "UNCERTAIN"
    summary = get_provider_status_summary()
    assert all(entry.live_accepted is False for entry in summary)

"""SECURITY-004 defensive security regression suite."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, settings
from app.core.security import create_access_token, decode_access_token
from app.main import create_application


def test_access_token_rejects_unexpected_issuer_and_audience():
    token = create_access_token("user-123")
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "user-123"
    assert "iss" not in decoded
    assert "aud" not in decoded

    now = datetime.now(timezone.utc)
    wrong_iss = jwt.encode(
        {
            "sub": "user-123",
            "iss": "other-issuer",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
            "type": "access",
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    assert decode_access_token(wrong_iss) is None

    wrong_aud = jwt.encode(
        {
            "sub": "user-123",
            "aud": "other-audience",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
            "type": "access",
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    assert decode_access_token(wrong_aud) is None

    missing_exp = jwt.encode(
        {
            "sub": "user-123",
            "iat": int(now.timestamp()),
            "type": "access",
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    assert decode_access_token(missing_exp) is None


def test_production_and_staging_reject_debug_true():
    for env in ("production", "staging"):
        with pytest.raises(ValueError, match="DEBUG must be False"):
            Settings(
                ENVIRONMENT=env,
                DEBUG=True,
                SECRET_KEY="A" * 40,
                OTP_PEPPER="B" * 40,
                SMS_PROVIDER="twilio",
                TWILIO_ACCOUNT_SID="AC" + "0" * 32,
                TWILIO_AUTH_TOKEN="t" * 32,
                TWILIO_FROM_NUMBER="+15550000000",
                ALLOWED_HOSTS=["api.aarogen.example"],
            )


def test_mfa_and_login_validation_errors_do_not_reflect_submitted_secrets():
    app = create_application()
    client = TestClient(app)
    unauth_mfa = client.post(
        f"{settings.API_V1_PREFIX}/auth/mfa/verify",
        json={"unexpected_secret": "999888"},
        headers={"Host": "localhost"},
    )
    assert unauth_mfa.status_code == 401

    login_422 = client.post(
        f"{settings.API_V1_PREFIX}/auth/login",
        json={"unexpected_secret": "999888"},
        headers={"Host": "localhost"},
    )
    assert login_422.status_code == 422
    assert "999888" not in login_422.text
    assert login_422.headers.get("cache-control") == "no-store"


def test_production_root_hides_documentation_link(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    app = create_application()
    client = TestClient(app)
    resp = client.get("/", headers={"Host": "localhost"})
    assert resp.status_code == 200
    body = resp.json()
    assert "documentation" not in body
    assert client.get(f"{settings.API_V1_PREFIX}/docs", headers={"Host": "localhost"}).status_code == 404
    assert client.get(f"{settings.API_V1_PREFIX}/openapi.json", headers={"Host": "localhost"}).status_code == 404

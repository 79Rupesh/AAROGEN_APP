"""Account verification and recovery regressions with the disposable SQLAlchemy fixture."""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update

from app.core.crypto import compute_blind_index
from app.core.database import AsyncSessionLocal
from app.models.audit import AuditEvent
from app.models.patient import OTPVerification
from app.models.user import User
from app.services.otp_service import _mock_provider


PASSWORD = "Synthetic-only.Password.002"


def identity():
    suffix = uuid.uuid4().int % 100_000_000
    return f"98{suffix:08}", f"android002-{uuid.uuid4().hex[:10]}@example.com"


async def begin(client, phone, purpose="REGISTRATION"):
    return await client.post("/api/v1/patients/otp/request", json={
        "phone_number": phone, "purpose": purpose,
    })


async def enroll(client, phone, email, code):
    return await client.post("/api/v1/patients/register", json={
        "phone_number": phone, "otp_code": code, "full_name": "TEST ONLY Android",
        "birth_year": 1991, "email": email, "password": PASSWORD,
    })


async def login(client, email, password=PASSWORD):
    # Use the JSON bearer contract regardless of cookies left in the testing client.
    client.cookies.clear()
    result = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert result.status_code == 200
    client.cookies.clear()
    return result.json()


def bearer(tokens):
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.mark.asyncio
async def test_android002_validation_does_not_echo_secrets(client):
    examples = [
        ("/patients/otp/verify", {"phone_number": "9870200030", "otp_code": "TEST-PRIVATE-OTP"}),
        ("/auth/password-reset/confirm", {"token": "TEST-PRIVATE-RESET", "new_password": "secret"}),
    ]
    for endpoint, payload in examples:
        result = await client.post(f"/api/v1{endpoint}", json=payload)
        assert result.status_code == 422
        body = result.json()
        sanitized = all(set(issue) == {"loc", "type", "msg"} for issue in body["detail"])
        assert sanitized
        assert result.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_android002_verification_expiry_and_verified_account(client):
    phone, email = identity()
    assert (await begin(client, phone, "UNSUPPORTED")).status_code == 422
    issued, duplicate = sorted(
        await asyncio.gather(begin(client, phone), begin(client, phone)),
        key=lambda response: response.status_code,
    )
    assert issued.status_code == 200
    assert issued.json()["resend_after_seconds"] > 0
    code = _mock_provider.sent_history[-1]["_dev_otp"]
    assert code not in issued.text
    assert duplicate.status_code == 429
    assert duplicate.headers["x-aarogen-error-code"] == "OTP_COOLDOWN"
    assert int(duplicate.headers["retry-after"]) > 0
    wrong = await enroll(client, phone, email, "000000")
    assert wrong.status_code == 400
    assert wrong.headers["x-aarogen-error-code"] == "OTP_INVALID"

    async with AsyncSessionLocal() as session:
        await session.execute(update(OTPVerification).where(
            OTPVerification.phone_blind_index == compute_blind_index(f"+91{phone}"),
            OTPVerification.purpose == "REGISTRATION",
        ).values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        await session.commit()

    expired = await enroll(client, phone, email, code)
    assert expired.status_code == 400
    assert expired.headers["x-aarogen-error-code"] == "OTP_EXPIRED"
    assert (await begin(client, phone)).status_code == 200
    fresh = _mock_provider.sent_history[-1]["_dev_otp"]
    verified = await enroll(client, phone, email, fresh)
    assert verified.status_code == 201
    assert len(verified.json()["permanent_patient_id"]) == 14
    assert (await enroll(client, phone, email, fresh)).status_code == 400
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    profile = await client.get("/api/v1/auth/me", headers=bearer(await login(client, email)))
    assert profile.status_code == 200
    assert profile.json()["is_phone_verified"] is True
    assert profile.json()["memberships"] == []
    async with AsyncSessionLocal() as session:
        event = await session.scalar(select(AuditEvent).where(
            AuditEvent.user_id == uuid.UUID(profile.json()["id"]),
            AuditEvent.event_type == "PATIENT_ACCOUNT_VERIFIED",
        ))
        assert event is not None and event.details == {}


@pytest.mark.asyncio
async def test_android002_recovery_acknowledgement_survives_provider_failure(client, monkeypatch):
    phone, email = identity()
    unknown, _ = identity()
    assert (await begin(client, phone)).status_code == 200
    assert (await enroll(client, phone, email, _mock_provider.sent_history[-1]["_dev_otp"])).status_code == 201
    attempts = []

    async def reject(*args):
        attempts.append(args[-1])
        return False

    monkeypatch.setattr(_mock_provider, "send_otp", reject)
    known_result = await begin(client, phone, "ID_RECOVERY")
    unknown_result = await begin(client, unknown, "ID_RECOVERY")
    assert known_result.status_code == unknown_result.status_code == 200
    assert known_result.json() == unknown_result.json()
    assert attempts == ["ID_RECOVERY"]
    for value in (phone, unknown):
        repeat = await begin(client, value, "ID_RECOVERY")
        assert repeat.status_code == 429
        assert repeat.headers["x-aarogen-error-code"] == "OTP_COOLDOWN"
    failed = await begin(client, unknown)
    assert failed.status_code == 503
    assert failed.headers["x-aarogen-error-code"] == "OTP_DELIVERY_UNCONFIRMED"
    assert (await begin(client, unknown)).status_code == 429


@pytest.mark.asyncio
async def test_android002_reset_expiry_and_session_revocation(client, reset_outbox):
    _, email = identity()
    _, unknown = identity()
    assert (await client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "TEST ONLY Reset", "password": PASSWORD,
    })).status_code == 201
    tokens = await login(client, email)

    async def request(address):
        return await client.post("/api/v1/auth/password-reset/request", json={"email": address})

    async def confirm(code):
        return await client.post("/api/v1/auth/password-reset/confirm", json={
            "token": code, "new_password": PASSWORD + ".changed",
        })

    known, missing = await request(email), await request(unknown)
    assert known.status_code == missing.status_code == 200 and known.json() == missing.json()
    assert len(reset_outbox) == 1
    code = reset_outbox[-1][1]
    assert code not in known.text
    async with AsyncSessionLocal() as session:
        await session.execute(update(User).where(User.email == email).values(
            password_reset_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        ))
        await session.commit()

    assert (await confirm(code)).status_code == 400
    assert (await request(email)).status_code == 200
    fresh = reset_outbox[-1][1]
    assert (await confirm(fresh)).status_code == 200
    assert (await confirm(fresh)).status_code == 400
    assert (await client.get("/api/v1/auth/me", headers=bearer(tokens))).status_code == 401
    assert (await client.post("/api/v1/auth/refresh", json={
        "refresh_token": tokens["refresh_token"],
    })).status_code == 401
    await login(client, email, PASSWORD + ".changed")
    async with AsyncSessionLocal() as session:
        event = await session.scalar(select(AuditEvent).join(User, User.id == AuditEvent.user_id).where(
            User.email == email, AuditEvent.event_type == "PASSWORD_RESET_COMPLETED",
        ))
        assert event is not None and event.details == {}


@pytest.mark.asyncio
async def test_android002_refresh_replay_revokes_live_family(client):
    _, email = identity()
    assert (await client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "TEST ONLY Rotation", "password": PASSWORD,
    })).status_code == 201
    initial = await login(client, email)

    async def refresh(tokens):
        client.cookies.clear()
        result = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        client.cookies.clear()
        return result

    rotated = await refresh(initial)
    assert rotated.status_code == 200
    current = rotated.json()
    assert current["refresh_token"] != initial["refresh_token"]
    assert (await client.get("/api/v1/auth/me", headers=bearer(current))).status_code == 200
    assert (await refresh(initial)).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers=bearer(current))).status_code == 401
    assert (await refresh(current)).status_code == 401
    async with AsyncSessionLocal() as session:
        event = await session.scalar(select(AuditEvent).join(User, User.id == AuditEvent.user_id).where(
            User.email == email, AuditEvent.event_type == "SECURITY_ALERT_TOKEN_REUSE",
        ).limit(1))
        assert event is not None


"""SECURITY-001-FIX: Argon2id rehash on login, TOTP MFA lifecycle, Redis RESP2 rate limiter, and error headers."""

import asyncio
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from argon2 import PasswordHasher
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.core.database import AsyncSessionLocal
from app.core.mfa import _totp_at_step
from app.core.rate_limit import check_rate_limit
from app.main import create_application
from app.models.audit import AuditEvent
from app.models.auth import UserSession
from app.models.user import User
from branch_test_support import sandbox_urls


@pytest.mark.asyncio
async def test_argon2id_transparent_rehash_on_login(client):
    sandbox_urls()
    pw = "Sec001Fix-StrongPass!42"
    legacy_hasher = PasswordHasher(time_cost=1, memory_cost=16384, parallelism=1, hash_len=32, salt_len=16)
    old_hash = legacy_hasher.hash(pw)
    email = f"sec001_{uuid4().hex[:8]}@example.com"

    async with AsyncSessionLocal() as db:
        u = User(email=email, full_name="Sec001 Doctor", password_hash=old_hash, is_active=True, is_doctor=True, is_doctor_verified=True)
        db.add(u)
        await db.commit()
        uid = u.id

    # Login triggers transparent Argon2id rehash to m=65536,t=2,p=4
    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": pw})
    assert login_res.status_code == 200, login_res.text

    async with AsyncSessionLocal() as db:
        refreshed = await db.get(User, uid)
        assert refreshed.password_hash != old_hash
        assert "m=65536,t=2,p=4" in refreshed.password_hash


@pytest.mark.asyncio
async def test_mfa_lifecycle_and_replay_protection(client):
    sandbox_urls()
    async with AsyncSessionLocal() as db:
        has_mfa = await db.scalar(text("SELECT to_regclass('public.user_mfa_factors')"))
    if not has_mfa:
        pytest.skip("Requires 0025_security_001_mfa schema")

    pw = "Sec001Fix-MfaPass!42"
    email = f"mfa001_{uuid4().hex[:8]}@example.com"
    legacy_hasher = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=4, hash_len=32, salt_len=16)
    async with AsyncSessionLocal() as db:
        u = User(email=email, full_name="Sec001 MFA Doctor", password_hash=legacy_hasher.hash(pw), is_active=True, is_doctor=True, is_doctor_verified=True)
        db.add(u)
        await db.commit()
        uid = u.id

    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": pw})
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    hdr = {"Authorization": f"Bearer {token}"}

    # 2. Enroll MFA (requires password)
    enroll = await client.post("/api/v1/auth/mfa/enroll", headers=hdr, json={"password": pw})
    assert enroll.status_code == 201, enroll.text
    secret = enroll.json()["secret"]
    recovery_codes = enroll.json()["recovery_codes"]
    assert len(recovery_codes) == 8

    # 3. Activate MFA with valid TOTP
    step = int(datetime.now(timezone.utc).timestamp() // 30)
    code1 = _totp_at_step(secret, step)
    act = await client.post("/api/v1/auth/mfa/activate", headers=hdr, json={"code": code1})
    assert act.status_code == 200 and act.json()["mfa_enabled"] is True

    # 4. Replay of the same TOTP step is rejected (403)
    replay = await client.post("/api/v1/auth/mfa/verify", headers=hdr, json={"code": code1})
    assert replay.status_code == 403

    # 5. Next step succeeds, and single-use recovery code works once then fails
    code2 = _totp_at_step(secret, step + 1)
    assert (await client.post("/api/v1/auth/mfa/verify", headers=hdr, json={"code": code2})).status_code == 200
    rec_ok = await client.post("/api/v1/auth/mfa/verify", headers=hdr, json={"code": recovery_codes[0]})
    assert rec_ok.status_code == 200 and rec_ok.json()["remaining_recovery_codes"] == 7
    assert (await client.post("/api/v1/auth/mfa/verify", headers=hdr, json={"code": recovery_codes[0]})).status_code == 403

    # 6. Disable MFA revokes existing session and writes audit event
    dis = await client.post("/api/v1/auth/mfa/disable", headers=hdr, json={"password": pw, "code": recovery_codes[1]})
    assert dis.status_code == 200 and dis.json()["mfa_enabled"] is False
    assert (await client.get("/api/v1/auth/me", headers=hdr)).status_code == 401

    async with AsyncSessionLocal() as db:
        ev_types = set((await db.scalars(select(AuditEvent.event_type).where(AuditEvent.user_id == uid))).all())
        assert {"MFA_ENROLLED", "MFA_ENABLED", "MFA_VERIFIED", "MFA_RECOVERY_USED", "MFA_DISABLED"}.issubset(ev_types)
        active_sessions = (await db.scalars(select(UserSession).where(UserSession.user_id == uid, UserSession.is_revoked.is_(False)))).all()
        assert len(active_sessions) == 0


@pytest.mark.asyncio
async def test_redis_distributed_rate_limiter_atomic_and_fail_closed(monkeypatch):
    counters: dict[str, int] = {}

    async def handle_redis(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        in_multi = False
        queued = []
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break
                assert line.startswith(b"*")
                argc = int(line[1:].strip())
                args = []
                for _ in range(argc):
                    len_line = await reader.readline()
                    sz = int(len_line[1:].strip())
                    val = (await reader.readexactly(sz)).decode("utf-8")
                    await reader.readexactly(2)
                    args.append(val)
                cmd = args[0].upper()
                if cmd == "MULTI":
                    in_multi = True
                    queued = []
                    writer.write(b"+OK\r\n")
                elif cmd == "EXEC":
                    in_multi = False
                    res = []
                    for q in queued:
                        qc = q[0].upper()
                        if qc == "INCR":
                            counters[q[1]] = counters.get(q[1], 0) + 1
                            res.append(f":{counters[q[1]]}\r\n".encode())
                        elif qc == "EXPIRE":
                            res.append(b":1\r\n")
                        elif qc == "TTL":
                            res.append(b":45\r\n")
                    writer.write(f"*{len(res)}\r\n".encode() + b"".join(res))
                elif in_multi:
                    queued.append(args)
                    writer.write(b"+QUEUED\r\n")
                else:
                    writer.write(b"+OK\r\n")
                await writer.drain()
        finally:
            writer.close()

    srv = await asyncio.start_server(handle_redis, "127.0.0.1", 0)
    port = srv.sockets[0].getsockname()[1]
    monkeypatch.setattr("app.core.rate_limit.settings.REDIS_URL", f"redis://127.0.0.1:{port}/0")
    try:
        r1 = await check_rate_limit("login:127.0.0.1", limit=2, window_seconds=60)
        r2 = await check_rate_limit("login:127.0.0.1", limit=2, window_seconds=60)
        r3 = await check_rate_limit("login:127.0.0.1", limit=2, window_seconds=60)
        assert r1.allowed and r1.count == 1 and r1.backend == "redis"
        assert r2.allowed and r2.count == 2
        assert not r3.allowed and r3.count == 3 and r3.retry_after_seconds == 45
    finally:
        srv.close()
        await srv.wait_closed()

    # Outage behavior: fail-closed returns allowed=False
    monkeypatch.setattr("app.core.rate_limit.settings.REDIS_URL", "redis://127.0.0.1:1/0")
    outage = await check_rate_limit("login:127.0.0.1", limit=2, window_seconds=60, fail_closed_on_redis_outage=True)
    assert not outage.allowed and outage.backend == "redis-fail-closed"


@pytest.mark.asyncio
async def test_security_headers_on_error_responses():
    app = create_application()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        unauth = await client.get("/api/v1/auth/me")
        not_found = await client.get("/api/v1/nonexistent-endpoint")
    for res, expected in ((unauth, 401), (not_found, 404)):
        assert res.status_code == expected
        assert res.headers.get("x-content-type-options") == "nosniff"
        assert res.headers.get("x-frame-options") == "DENY"
        assert res.headers.get("cache-control") == "no-store"

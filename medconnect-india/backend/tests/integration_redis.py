"""TEST ONLY live Redis 7+ capability checks, isolated local instance only."""
import asyncio
import secrets
import shutil
import subprocess
import time
import pytest
from uuid import uuid4

from app.core.config import settings
from app.core.rate_limit import redis_atomic_incr, check_rate_limit, check_redis_health
from integration_stage import free_port

SERVER=shutil.which("redis-server")


@pytest.mark.asyncio
async def test_disconnected_counter_never_authorizes_a_protected_action(monkeypatch):
    """Simulated wire break only. Never connect to a configured Redis instance."""
    opened = 0

    async def interrupt(reader, writer):
        nonlocal opened
        opened += 1
        try:
            await reader.read(512)
        finally:
            writer.close()
            await writer.wait_closed()

    async with await asyncio.start_server(interrupt, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        monkeypatch.setattr(settings, "REDIS_URL", f"redis://127.0.0.1:{port}/0")
        for _ in range(2):
            result = await check_rate_limit(uuid4().hex, 3, 20, fail_closed_on_redis_outage=True)
            assert not result.allowed
        assert opened == 2


@pytest.mark.asyncio
@pytest.mark.skipif(not SERVER,reason="Requires a real local Redis 7+ binary")
async def test_real_scoped_counter_expiration_and_invalidation(tmp_path):
    """Disposable authenticated loopback counters. No production URL or patient data."""
    from app.core.rate_limit import _resp_encode, _read_resp_value
    port = free_port()
    password = secrets.token_hex(32)
    config = tmp_path / "limits.conf"
    config.write_text(f"bind 127.0.0.1\nport {port}\nprotected-mode yes\nrequirepass {password}\n"
                      "maxmemory 32mb\nmaxmemory-policy noeviction\nsave \"\"\nappendonly no\n")
    url = f"redis://:{password}@127.0.0.1:{port}/0"
    proc = subprocess.Popen([SERVER, str(config)], cwd=tmp_path,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            assert proc.poll() is None
            try:
                if await check_redis_health(url):
                    break
            except OSError:
                pass
            await asyncio.sleep(.1)
        assert await check_redis_health(url)
        a, b = ("TEST_ONLY:" + uuid4().hex + ":same" for _ in range(2))
        assert (await redis_atomic_incr(url, a, 1))[0] == 1
        assert (await redis_atomic_incr(url, b, 60))[0] == 1
        await asyncio.sleep(1.2)
        assert (await redis_atomic_incr(url, a, 60))[0] == 1
        async with asyncio.timeout(3):
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            try:
                writer.write(_resp_encode("AUTH", password) + _resp_encode("DEL", a))
                await writer.drain()
                await _read_resp_value(reader)
                assert await _read_resp_value(reader) == 1
            finally:
                writer.close()
                await writer.wait_closed()
        assert (await redis_atomic_incr(url, a, 60))[0] == 1
        assert (await redis_atomic_incr(url, b, 60))[0] == 2
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.mark.asyncio
async def test_whole_exchange_deadline():
    finished=asyncio.Event()
    async def stalled(reader,writer):
        await reader.read(256)
        await reader.read()
        writer.close()
        finished.set()
    async with await asyncio.start_server(stalled,"127.0.0.1",0) as server:
        port=server.sockets[0].getsockname()[1]
        before=time.monotonic()
        with pytest.raises(TimeoutError):
            await redis_atomic_incr(f"redis://127.0.0.1:{port}/0","TEST_ONLY",30,timeout_seconds=.3)
        assert time.monotonic()-before < 3
        await asyncio.wait_for(finished.wait(),3)


async def process_counts(url, bucket):
    """Two independent Python interpreters, synchronized after imports."""
    import json
    import sys
    from integration_stage import clean_env

    probe = """
import asyncio, json, sys
from app.core.config import settings
from app.core.rate_limit import check_rate_limit
async def main():
    print("READY", flush=True)
    settings.REDIS_URL, bucket = json.loads(sys.stdin.readline())
    rows = await asyncio.gather(*(check_rate_limit(bucket, 5, 120) for _ in range(6)))
    print(json.dumps([[r.backend, r.count, r.allowed] for r in rows]))
asyncio.run(main())
"""
    children = []
    try:
        for _ in range(2):
            children.append(await asyncio.create_subprocess_exec(
                sys.executable, "-c", probe, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=clean_env() | dict(ENVIRONMENT="testing", INTEGRATION_JOB="TEST_ONLY")))
        for child in children:
            assert (await asyncio.wait_for(child.stdout.readline(), 45)).strip() == b"READY"
        outputs = await asyncio.wait_for(asyncio.gather(*(
            child.communicate(json.dumps([url, bucket]).encode() + b"\n")
            for child in children)), 30)
        assert all(child.returncode == 0 for child in children)
        return [row for out, _ in outputs for row in json.loads(out)]
    finally:
        for child in children:
            if child.returncode is None:
                child.kill()
                await child.wait()


async def assert_http_denied(actor):
    """Exercise the actual doctor dependency on an isolated ASGI test app."""
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from fastapi import FastAPI, Request
    from httpx import AsyncClient, ASGITransport
    from app.api.doctor_access import require_doctor_session

    app = FastAPI()
    db = AsyncMock()

    @app.get("/test/encrypted")
    async def probe(request: Request):
        await require_doctor_session(request, SimpleNamespace(id=actor, is_doctor=True, is_doctor_verified=True), db)
        pytest.fail("Sensitive request was not rejected")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/test/encrypted")
    assert response.status_code == 429 and int(response.headers["retry-after"]) > 0
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_sensitive_outage_returns_http_429(monkeypatch):
    # Reserve the port without a listener. No traffic can reach a user service.
    import socket
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
        monkeypatch.setattr(settings, "REDIS_URL", f"redis://127.0.0.1:{port}/0")
        await assert_http_denied(uuid4())


@pytest.mark.asyncio
@pytest.mark.skipif(not SERVER,reason="No local redis-server binary")
async def test_real_authenticated_redis(tmp_path,monkeypatch):
    secret=secrets.token_hex(32)
    port=free_port()
    config=tmp_path/"redis.conf"
    config.write_text(f"bind 127.0.0.1\\nprotected-mode yes\\nport {port}\\nrequirepass {secret}\\nappendonly yes\\nappendfsync always\\n")
    url=f"redis://:{secret}@127.0.0.1:{port}/0"
    monkeypatch.setattr(settings,"REDIS_URL",url)
    bucket=uuid4().hex
    for phase in (0,1):
        proc=subprocess.Popen([SERVER,str(config)],cwd=tmp_path,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                if proc.poll() is not None:
                    pytest.fail("Isolated Redis exited")
                try:
                    if await check_redis_health(url):
                        break
                except ConnectionError:
                    await asyncio.sleep(.2)
            assert await check_redis_health(url)
            with pytest.raises(RuntimeError):
                await check_redis_health(f"redis://:invalid@127.0.0.1:{port}/0")
            if phase==0:
                rows = await process_counts(url, bucket)
                assert all(row[0] == "redis" for row in rows)
                assert sorted(row[1] for row in rows) == list(range(1,13))
                assert sum(row[2] for row in rows) == 5
                actor = uuid4()
                for _ in range(20):
                    assert (await check_rate_limit(f"doctor-pdf-{actor}",20,60)).allowed
                await assert_http_denied(actor)
            else:
                assert (await check_rate_limit(bucket,5,120)).count==13
        finally:
            proc.terminate()
            proc.wait(timeout=10)
        assert not (await check_rate_limit(bucket,5,120,fail_closed_on_redis_outage=True)).allowed
        await assert_http_denied(uuid4())
        from app.core.database import AsyncSessionLocal
        from sqlalchemy.engine import make_url
        database = make_url(settings.DATABASE_URL)
        assert (settings.ENVIRONMENT == "testing" and database.host == "127.0.0.1"
                and database.database == "aarogen_auth004_test")
        async with AsyncSessionLocal() as session:
            fallback = await check_rate_limit(uuid4().hex,5,120,session=session)
            assert fallback.backend == "postgres" and fallback.allowed
            await session.rollback()

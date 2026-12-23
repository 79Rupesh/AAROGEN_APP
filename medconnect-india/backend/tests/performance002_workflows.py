"""TEST ONLY. Real API assertions in the disposable parity database."""

import asyncio
from collections import Counter, defaultdict
import os
from time import perf_counter as now
from uuid import uuid4

import httpx
import psycopg
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from performance001 import guard, stats, write


async def pool():
    """Interrupt only our own single test connection in the guarded cluster."""
    guard()
    from app.core.database import set_tenant_context
    from sqlalchemy.ext.asyncio import async_sessionmaker

    engine = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        pool_pre_ping=True,
        pool_timeout=0.25,
    )
    session = async_sessionmaker(engine)
    measurements = []
    try:
        for _ in range(12):
            async with session() as db:
                start = now()
                await db.connection()
                measurements.append(1000 * (now() - start))
                assert not await db.scalar(
                    text("SELECT current_setting('app.current_tenant_id',true)")
                )
                lab = uuid4()
                await set_tenant_context(db, lab)
                assert str(lab) == await db.scalar(
                    text("SELECT current_setting('app.current_tenant_id')")
                )
                await db.rollback()
        from sqlalchemy.exc import TimeoutError as PoolTimeout

        async with engine.connect():
            try:
                async with engine.connect():
                    raise AssertionError("Unexpected pool overflow")
            except PoolTimeout:
                pass
        async with session() as db:
            try:
                await db.execute(text("SET LOCAL statement_timeout='100ms'"))
                await db.execute(text("SELECT pg_sleep(1)"))
                raise AssertionError("Statement timeout expected")
            except DBAPIError as exc:
                assert exc.orig.sqlstate == "57014"
                await db.rollback()
        async with session() as db:
            await set_tenant_context(db, uuid4())
            pid = await db.scalar(text("SELECT pg_backend_pid()"))
            with psycopg.connect(
                os.environ["AUTH004_ADMIN_URL"].replace("postgresql+psycopg:", "postgresql:")
            ) as ctl:
                assert ctl.execute(
                    """select pg_terminate_backend(pid) from pg_stat_activity
                    where pid=%s and datname=current_database() and usename='medconnect_app_user'
                    and state='idle in transaction'""",
                    (pid,),
                ).fetchone() == (True,)
            try:
                await db.execute(text("select 1"))
                raise AssertionError("Expected interrupted transaction")
            except DBAPIError as exc:
                assert exc.connection_invalidated
                await db.rollback()
        async with session() as db:
            assert pid != await db.scalar(text("select pg_backend_pid()"))
            assert not await db.scalar(text("SELECT current_setting('app.current_tenant_id',true)"))
        assert engine.pool.checkedout() == 0
        write(
            "pool",
            dict(
                acquisitionMs=stats(measurements),
                tenants=12,
                exhaustion=True,
                statementTimeout=True,
                connectionReplacement=True,
                finalCheckouts=0,
            ),
        )
    finally:
        await engine.dispose()


async def mixed():
    guard()
    from app.core.security import hash_password, verify_password
    from performance001 import cpu, footprint

    # Isolate the password verifier from session I/O. Do not log input or hash.
    sample = uuid4().hex + "Qa!"
    verifier = hash_password(sample)
    wall, core = [], []
    for _ in range(8):
        if footprint()["availableMiB"] < 480:
            raise RuntimeError("Verification sample memory reserve")
        t, c = now(), cpu()
        assert verify_password(sample, verifier)
        core.append((cpu() - c) * 1000)
        wall.append((now() - t) * 1000)
        await asyncio.sleep(0.2)
    write("verifier", dict(elapsedMs=stats(wall), cpuMs=stats(core)))

    from app.main import app
    from app.core.database import engine
    from test_finance_001 import test_finance_e2e_payment_webhook_refund_ledger_and_reconciliation
    from test_admin_001 import _setup_admin_fixture
    from lab002_acceptance import seeded_world, PREFIX, PASS
    from session_helpers import activate_test_factor

    durations = defaultdict(list)
    statuses = Counter()

    async def timed(label, call):
        tick = now()
        r = await call
        durations[label].append(1000 * (now() - tick))
        statuses[str(r.status_code)] += 1
        return r

    class Contenders(httpx.AsyncClient):
        webhook = False
        approval = False

        async def post(self, path, *args, **kw):
            label = "financeWrite"
            if path.endswith("/webhooks/synthetic"):
                label = "callback"
            elif path.endswith("/approve"):
                label = "refund"

            async def send():
                return await timed(label, super(Contenders, self).post(path, *args, **kw))

            # The FINANCE-001 flow first rejects an invalid and a stale signature,
            # then rejects self-approval and premature approval.
            if label in {"callback", "refund"} and len(durations[label]) == 2:
                pair = await asyncio.gather(send(), send())
                if label == "callback":
                    assert all(r.status_code == 200 for r in pair)
                    assert sorted(r.json()["duplicate"] for r in pair) == [False, True]
                    self.webhook = True
                    return next(r for r in pair if not r.json()["duplicate"])
                codes = sorted(r.status_code for r in pair)
                assert codes in ([200, 409], [200, 200]), codes
                if codes == [200, 200]:
                    assert pair[0].json()["id"] == pair[1].json()["id"]
                    assert all(r.json()["status"] == "COMPLETED" for r in pair)
                    assert sorted(r.json()["already_completed"] for r in pair) == [False, True]
                self.approval = True
                return next(r for r in pair if r.status_code == 200)
            return await send()

        async def get(self, path, *args, **kw):
            if path == "/api/v1/admin/overview":
                return await super().get(path, *args, **kw)
            return await timed(
                "ledger" if path.endswith("/ledger") else "financeRead",
                super().get(path, *args, **kw),
            )

    async with Contenders(
        transport=httpx.ASGITransport(app=app), base_url="https://127.0.0.1", trust_env=False
    ) as api:
        await test_finance_e2e_payment_webhook_refund_ledger_and_reconciliation(api)
        assert api.webhook and api.approval
        write(
            "financial",
            dict(
                ms={k: stats(v) for k, v in durations.items()},
                status=dict(statuses),
                duplicateEvent=True,
                refundContenders=True,
                matchedLedger=True,
            ),
        )
        durations.clear()
        statuses.clear()
        fx = await _setup_admin_fixture()
        super_admin = {"Authorization": "Bearer " + fx["admin_mfa"]}
        async with seeded_world() as w:
            await activate_test_factor(w.api, w.h[6], PASS)
            entries = f"/api/v1/doctors/clinical-entries?consent_id={w.consent}"
            for _ in range(4):
                calls = [
                    timed("directory", w.api.get(PREFIX + "/directory", params={"q": w.tag})),
                    timed(
                        "catalogue",
                        w.api.get(w.url + "/catalog", params={"day": w.day.isoformat()}),
                    ),
                    timed("patient", w.api.get(PREFIX + "/me", headers=w.h[0])),
                    timed("doctor", w.api.get(entries, headers=w.h[6])),
                    timed("owner", w.api.get(w.url + "/operations", headers=w.h[2])),
                    timed("platform", api.get("/api/v1/admin/overview", headers=super_admin)),
                ]
                for i in (3, 4, 5, 7):
                    calls.append(
                        timed("staff" + str(i), w.api.get("/api/v1/auth/me", headers=w.h[i]))
                    )
                rows = await asyncio.gather(*calls)
                assert all(r.status_code == 200 for r in rows), [r.status_code for r in rows]
                assert rows[2].json() == []
                for r, i in zip(rows[6:], (3, 4, 5, 7)):
                    assert r.json()["id"] == str(w.users[i].id)
                await asyncio.sleep(0.5)

            async def race(name, path, body):
                return await asyncio.gather(
                    *(timed(name, w.api.post(path, json=body, headers=w.h[0])) for _ in range(2))
                )

            made = await race("booking", w.url + "/bookings", w.payload)
            assert all(r.status_code in (200, 201) for r in made)
            assert made[0].json() == made[1].json()
            booking = w.url + "/bookings/" + made[0].json()["id"]
            moved = await race(
                "move",
                booking + "/reschedule",
                {"starts": w.slots[1]["starts"], "reason": "TEST ONLY reschedule"},
            )
            assert 200 in [r.status_code for r in moved] and all(
                r.status_code in (200, 409) for r in moved
            )
            cancelled = await race(
                "cancel", booking + "/cancel", dict(reason="TEST ONLY cancellation")
            )
            assert all(
                r.status_code == 200 and r.json()["status"] == "CANCELLED" for r in cancelled
            )
            available = await w.api.post(
                w.url + "/availability", json=dict(codes=["CBC"], day=w.day.isoformat())
            )
            assert available.json()["slots"] == w.slots
            revoke, read = await asyncio.gather(
                timed("revoke", w.api.post(f"/api/v1/consent/{w.consent}/revoke", headers=w.h[0])),
                timed("readDuringRevoke", w.api.get(entries, headers=w.h[6])),
            )
            assert revoke.status_code == 200 and read.status_code in (200, 403)
            assert (await w.api.get(entries, headers=w.h[6])).status_code == 403
            with psycopg.connect(w.admin) as admin:
                admin.execute("UPDATE users SET is_active=false WHERE id=%s", (w.users[3].id,))
            assert (await w.api.get("/api/v1/auth/me", headers=w.h[3])).status_code == 403
    assert engine.sync_engine.pool.checkedout() == 0
    write(
        "mixed",
        dict(
            ms={k: stats(v) for k, v in durations.items()},
            status=dict(statuses),
            capacityRestored=True,
            afterRevokeDenied=True,
            afterSuspensionDenied=True,
        ),
    )
    await engine.dispose()

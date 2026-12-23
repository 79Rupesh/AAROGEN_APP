"""PERFORMANCE-001 TEST ONLY. Entry via run_parity --backend-integration only."""

import asyncio
from collections import Counter
from contextlib import suppress
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import statistics
import sys
from time import perf_counter as now
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import psutil
import psycopg
from sqlalchemy import event, text


def guard():
    if not __debug__:
        raise RuntimeError("Performance verification requires assertions")
    if os.getenv("ENVIRONMENT") != "testing" or os.getenv("SMS_PROVIDER") != "mock":
        raise RuntimeError("Disposable parity runner required")
    urls = [urlsplit(os.environ[k]) for k in ("DATABASE_URL", "AUTH004_ADMIN_URL")]
    if (
        any(
            u.hostname != "127.0.0.1"
            or u.path != "/aarogen_auth004_test"
            or u.query
            or u.fragment
            or not u.port
            or u.port == 5432
            for u in urls
        )
        or urls[0].port != urls[1].port
    ):
        raise RuntimeError("Disposable parity database required")
    if [u.username for u in urls] != ["medconnect_app_user", "fixture_admin"]:
        raise RuntimeError("Unexpected roles")
    with psycopg.connect(urls[1].geturl().replace("postgresql+psycopg:", "postgresql:")) as c:
        data = Path(c.execute("show data_directory").fetchone()[0]).resolve()
        if not (
            data.name == "pgdata"
            and data.parent.name.startswith("aarogen-auth-")
            and data.parent.parent == Path(os.environ["TEMP"]).resolve()
        ):
            raise RuntimeError("Only use the freshly provisioned temporary cluster")
        assert (
            c.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            == "0037_clinical_acceptance"
        )
    return data


def stats(samples):
    a = sorted(samples)
    if not a:
        return {"n": 0}

    def quant(p):
        return round(a[math.ceil(p * len(a)) - 1], 3)

    return dict(
        n=len(a),
        minimum=round(a[0], 3),
        median=round(statistics.median(a), 3),
        p90=quant(0.90),
        p95=quant(0.95),
        p99=quant(0.99),
        maximum=round(a[-1], 3),
    )


def write(kind, data):
    folder = Path(os.environ["PERF_RESULTS"]).resolve(strict=True)
    if folder.name != "results" or folder.parent.name not in {"performance-001", "performance-002"}:
        raise RuntimeError("Expected private benchmark output folder")
    tag = os.environ["PERF_TAG"]
    if not tag.isalnum():
        raise ValueError("Simple output name required")
    with (folder / f"{tag}-{kind}.json").open("x", encoding="utf8") as f:
        json.dump(
            dict(mode="TEST ONLY", utc=datetime.now(timezone.utc).isoformat(), result=data),
            f,
            indent=2,
        )


def cpu():
    v = psutil.Process().cpu_times()
    return v.system + v.user


def footprint():
    proc = psutil.Process()
    disk = psutil.disk_usage(os.environ["TEMP"])
    return dict(
        rssMiB=round(proc.memory_info().rss / 2**20, 2),
        availableMiB=round(psutil.virtual_memory().available / 2**20),
        handles=proc.num_handles() if hasattr(proc, "num_handles") else proc.num_fds(),
        diskFreeMiB=round(disk.free / 2**20),
    )


def observe():
    from app.core.database import engine

    times = []
    holds = []

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def start(conn, cursor, sql, parameters, ctx, many):
        ctx._perf_start = now()

    @event.listens_for(engine.sync_engine, "after_cursor_execute")
    def end(conn, cursor, sql, parameters, ctx, many):
        times.append((now() - ctx._perf_start) * 1000)

    @event.listens_for(engine.sync_engine, "checkout")
    def checkout(dbapi, record, proxy):
        record.info["perf_start"] = now()

    @event.listens_for(engine.sync_engine, "checkin")
    def checkin(dbapi, record):
        if "perf_start" in record.info:
            holds.append((now() - record.info.pop("perf_start")) * 1000)

    return times, holds


async def load(endurance, probe=None):
    from app.main import app
    from app.models.patient import GlobalPatient
    from app.models.user import User
    from app.services import health_id_v1
    from app.core.security import hash_password
    from app.core.database import AsyncSessionLocal, engine, set_tenant_context
    from session_helpers import issue_test_token

    sql, holds = observe()
    pool = engine.sync_engine.pool
    password = uuid4().hex + "Qa!"
    hashed = hash_password(password)
    identities = []
    auth = []
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=True)
    async with httpx.AsyncClient(
        transport=transport, base_url="https://127.0.0.1", trust_env=False
    ) as client:

        async def seed(n):
            async with AsyncSessionLocal() as s:
                for _ in range(len(identities), n):
                    tag = uuid4().hex
                    person = GlobalPatient(
                        full_name="TEST ONLY",
                        blind_index_phone=tag,
                        permanent_patient_id=health_id_v1.generate(),
                    )
                    s.add(person)
                    await s.flush()
                    user = User(
                        full_name="TEST ONLY",
                        global_patient_id=person.id,
                        email=tag + "@example.com",
                        password_hash=hashed,
                        is_phone_verified=True,
                    )
                    s.add(user)
                    await s.flush()
                    identities.append((user.id, person.permanent_patient_id, user.email))
                await s.commit()
            for uid, _, _ in identities[len(auth) :]:
                if endurance:
                    # A single real test login maintains its own cookie jar.
                    auth.append({})
                else:
                    auth.append({"Authorization": "Bearer " + await issue_test_token(uid)})

        await seed(1)
        output = {"transport": "FastAPI ASGI in-process, no network", "stages": []}
        if not endurance:
            steps = {}
            for name, path in (
                ("login", "login"),
                ("rotate", "refresh"),
                ("session", "me"),
                ("logout", "logout"),
                ("denied", "me"),
            ):
                tick = now()
                if path == "me":
                    reply = await client.get("/api/v1/auth/me")
                else:
                    headers = {"X-CSRF-Token": client.cookies.get("csrf_token", "")}
                    params = (
                        dict(json=dict(email=identities[0][2], password=password))
                        if name == "login"
                        else {}
                    )
                    reply = await client.post("/api/v1/auth/" + path, headers=headers, **params)
                steps[name] = [reply.status_code, round(1000 * (now() - tick), 3)]
                if reply.status_code != (401 if name == "denied" else 200):
                    raise RuntimeError(f"TEST ONLY {name} {reply.status_code}")
            client.cookies.clear()
            output["loginCycle"] = steps

        # Transaction-local context must be empty after rollback or task cancellation.
        async def cancelled(ready):
            async with AsyncSessionLocal() as s:
                await set_tenant_context(s, uuid4())
                ready.set()
                await asyncio.sleep(60)

        ready = asyncio.Event()
        job = asyncio.create_task(cancelled(ready))
        await asyncio.wait_for(ready.wait(), 10)
        job.cancel()
        with suppress(asyncio.CancelledError):
            await job
        async with AsyncSessionLocal() as s:
            assert not await s.scalar(text("select current_setting('app.current_tenant_id',true)"))
        assert pool.checkedout() == 0
        output["cancelCleanup"] = True
        routes = ["/auth/me", "/patients/card", "/patients/me/reports"]

        async def stage(n, rounds):
            if probe:
                probe.reset()
                probe.expected = n * rounds
            sql.clear()
            holds.clear()
            samples = {k: [] for k in routes}
            flow = []
            start = now()
            first = footprint()
            core = cpu()
            psutil.cpu_percent()
            peak = 0
            counts = Counter()
            stopped = []

            async def visit(i):
                nonlocal peak
                await asyncio.sleep((i % n) * 0.5 / n)
                for cycle in range(rounds):
                    if stopped:
                        return
                    tick = now()
                    for path in routes:
                        then = now()
                        try:
                            res = await asyncio.wait_for(
                                client.get("/api/v1" + path, headers=auth[i]), timeout=5
                            )
                            counts[str(res.status_code)] += 1
                            counts["bodyBytes"] += len(res.content)
                            if res.status_code != 200:
                                stopped.append("HTTP " + str(res.status_code))
                                return
                            reply = res.json()
                            if path == "/auth/me":
                                assert reply["id"] == str(identities[i][0])
                            if path == "/patients/card":
                                assert reply["permanent_patient_id"] == identities[i][1]
                            if path.endswith("reports"):
                                assert reply == []
                        except TimeoutError:
                            counts["timeout"] += 1
                            stopped.append("timeout")
                            return
                        except Exception as e:
                            raise RuntimeError(
                                "TEST ONLY " + path + " " + type(e).__name__
                            ) from None
                        finally:
                            samples[path].append(1000 * (now() - then))
                        await asyncio.sleep(0.1)
                    flow.append(1000 * (now() - tick))
                    if cycle + 1 < rounds:
                        wait_start = now()
                        await asyncio.sleep(0.65)
                        if probe:
                            probe.pacing.append((now() - wait_start - 0.65) * 1000)

            tasks = [asyncio.create_task(visit(i)) for i in range(n)]
            try:
                while not all(t.done() for t in tasks):
                    peak = max(peak, pool.checkedout())
                    if probe:
                        probe.poll(stopped)
                    if psutil.virtual_memory().available < 320 * 2**20:
                        stopped.append("low available RAM")
                    await asyncio.sleep(0.02)
                await asyncio.gather(*tasks)
            finally:
                for t in tasks:
                    t.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
            sec = now() - start
            values = sum(samples.values(), [])
            errors = len(values) - counts["200"] - counts["403"] - counts["429"]
            latency = stats(values)
            host = psutil.cpu_percent()
            if latency.get("p95", 0) > 300:
                stopped.append("p95 >300ms")
            if host >= 95:
                stopped.append("CPU >=95%")
            assert pool.checkedout() == 0
            with psycopg.connect(
                os.environ["AUTH004_ADMIN_URL"].replace("postgresql+psycopg:", "postgresql:")
            ) as c:
                waiters = c.execute("SELECT count(*) FROM pg_locks WHERE NOT granted").fetchone()[0]
                connections = c.execute(
                    "SELECT count(*) FROM pg_stat_activity WHERE datname=current_database()"
                ).fetchone()[0]
                pending = c.execute("SELECT count(*) FROM mobile_notice.outbox").fetchone()[0]
            row = dict(
                users=n,
                seconds=round(sec, 3),
                rps=round(len(values) / sec, 2),
                flowsPerMin=round(len(flow) * 60 / sec, 2),
                completed=len(flow),
                requestMs=latency,
                endpoints={k: stats(v) for k, v in samples.items()},
                workflowMs=stats(flow),
                sqlMs=stats(sql),
                holdMs=stats(holds),
                peakCheckedOut=peak,
                endCheckedOut=pool.checkedout(),
                connections=connections,
                waitingLocks=waiters,
                outboxRows=pending,
                hostCpuPct=host,
                processCorePct=round(100 * (cpu() - core) / sec, 2),
                before=first,
                after=footprint(),
                counts=dict(counts),
                unexpected=errors,
                stop=sorted(set(stopped)),
            )
            if probe:
                probe.finish(row)
                stopped[:] = row["stop"]
                write("stage" + str(len(output["stages"]) + 1), row)
            output["stages"].append(row)
            print("TEST ONLY stage", n, len(values), latency.get("p95"), row["stop"], flush=True)
            return not stopped

        start = now()
        if endurance:
            if probe and not await probe.ready(1):
                raise RuntimeError("Insufficient pre-stage resources")
            # Exercise normal CSRF-protected rotation before the 15-minute JWT expiry.
            output["sessionActions"] = {}

            async def session_action(action):
                tick = now()
                if action == "login":
                    reply = await client.post(
                        "/api/v1/auth/login", json=dict(email=identities[0][2], password=password)
                    )
                elif action == "denied":
                    reply = await client.get("/api/v1/auth/me")
                else:
                    csrf = client.cookies["csrf_token"]
                    reply = await client.post(
                        "/api/v1/auth/" + action, headers={"X-CSRF-Token": csrf}
                    )
                output["sessionActions"][action] = [
                    reply.status_code,
                    round(1000 * (now() - tick), 3),
                ]
                if reply.status_code != (401 if action == "denied" else 200):
                    raise RuntimeError(f"TEST ONLY {action} {reply.status_code}")

            await session_action("login")
            start = now()
            for k in range(probe.minutes if probe else 15):
                if k and k % 8 == 0:
                    await session_action("refresh")
                    if probe:
                        probe.rotations.append(output["sessionActions"]["refresh"][1])
                passed = await stage(1, 60)
                if not passed:
                    break
                await asyncio.sleep(max(0, 60 * (k + 1) - (now() - start)))
                write("minute" + str(k + 1), output["stages"][-1])
            if passed:
                await session_action("logout")
                await session_action("denied")
                assert pool.checkedout() == 0
        else:
            for n in probe.stages if probe else (1, 10, 25, 50, 100, 250, 500):
                if psutil.virtual_memory().available < 480 * 2**20 or (n > 100 and not probe):
                    output["limit"] = "Memory reserve / 100-user local cap"
                    break
                if n > 100 and not await probe.ready(n):
                    output["limit"] = "Insufficient pre-seed resources"
                    break
                await seed(n)
                if probe and not await probe.ready(n):
                    output["limit"] = "Insufficient pre-stage resources"
                    break
                if not await stage(n, max(4, 20 // n)):
                    break
        output["elapsed"] = round(now() - start, 3)
        if probe:
            output["rotationMs"] = stats(probe.rotations)
            output["profile"] = probe.profile
            output["reserves"] = probe.reserves
            output["pool"] = dict(size=pool.size(), maximum=pool.size() + pool._max_overflow)
        write("run", output)
        assert output["stages"]
    await engine.dispose()
    if probe and (output.get("limit") or any(row["stop"] for row in output["stages"])):
        raise SystemExit(2)


async def finance():
    """Replay the exact finance suite with independent identities and assert every response."""
    from app.main import app
    from app.core.database import engine, AsyncSessionLocal, set_tenant_context
    from sqlalchemy.exc import DBAPIError
    from test_finance_001 import test_finance_e2e_payment_webhook_refund_ledger_and_reconciliation

    try:
        async with AsyncSessionLocal() as db:
            await set_tenant_context(db, uuid4())
            await db.execute(text("SET LOCAL statement_timeout = '100ms'"))
            await db.execute(text("SELECT pg_sleep(1)"))
            raise AssertionError("Expected disposable statement timeout")
    except DBAPIError as exc:
        assert exc.orig.sqlstate == "57014"
    async with AsyncSessionLocal() as db:
        assert not await db.scalar(text("SELECT current_setting('app.current_tenant_id',true)"))
    durations, flows, statuses = {}, [], Counter()

    class TimedTransport(httpx.ASGITransport):
        async def handle_async_request(self, request):
            start = now()
            response = await super().handle_async_request(request)
            key = f"step{len(trial) + 1}_{request.method}_{response.status_code}"
            durations.setdefault(key, []).append(1000 * (now() - start))
            statuses[str(response.status_code)] += 1
            trial.append(key)
            return response

    for _ in range(5):
        trial = []
        async with httpx.AsyncClient(
            transport=TimedTransport(app=app), base_url="https://127.0.0.1", trust_env=False
        ) as client:
            tick = now()
            await test_finance_e2e_payment_webhook_refund_ledger_and_reconciliation(client)
            flows.append(1000 * (now() - tick))
        assert engine.sync_engine.pool.checkedout() == 0
        await asyncio.sleep(1)
    assert all(len(samples) == 5 for samples in durations.values())
    write(
        "finance",
        dict(
            rollback=True,
            status=dict(statuses),
            includingSetupMs=stats(flows),
            requestMs=stats(sum(durations.values(), [])),
            stepMs={k: stats(v) for k, v in durations.items()},
        ),
    )
    await engine.dispose()


if __name__ == "__main__":
    guard()
    kind = sys.argv[1]
    if kind in ("load", "endurance"):
        asyncio.run(load(kind == "endurance"), loop_factory=asyncio.SelectorEventLoop)
    elif kind in ("history", "paired"):
        from performance_history import run

        asyncio.run(run(paired=kind == "paired"), loop_factory=asyncio.SelectorEventLoop)
    elif kind == "edge":
        from performance_edge import run

        run()
    elif kind == "finance":
        asyncio.run(finance(), loop_factory=asyncio.SelectorEventLoop)

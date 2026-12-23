"""Isolated TEST ONLY. Call through run_parity.py --performance002."""

import asyncio
from collections import Counter
from contextlib import ExitStack
import gc
import os
import sys
from time import perf_counter as now
from unittest.mock import patch

import psutil
from sqlalchemy import event
from performance001 import guard, load, stats


def staging_reserve():
    """Additional gate for large, disposable, in-process runs on a provisioned host."""
    mem = psutil.virtual_memory()
    return (
        os.getenv("P2_STAGING") == "ISOLATED_TEST_ONLY"
        and (psutil.cpu_count() or 0) >= 8
        and mem.total >= 15 * 2**30
        and mem.available >= 6 * 2**30
        and psutil.disk_usage(os.environ["TEMP"]).free >= 30 * 2**30
    )


class Probe:
    """Per-stage telemetry. Never retain SQL, parameters, credentials or identifiers."""

    def __init__(self, profile):
        self.profile = profile
        self.minutes = int(os.getenv("P2_MINUTES", "30"))
        if self.minutes not in (30, 60, 240, 480):
            raise ValueError("Choose a supported endurance duration")
        limit = int(os.getenv("P2_LIMIT", "25"))
        ladder = (1, 5, 10, 15, 20, 25, 50, 100, 250, 500, 1000)
        if limit not in ladder or (limit > 100 and (profile != "paced" or not staging_reserve())):
            raise ValueError(
                "Large stages require an isolated staging host with sufficient reserve"
            )
        self.stages = [n for n in ladder if n <= limit]
        self.rotations = []
        self.reserves = []
        self.expected = 0
        self.reset()

    async def ready(self, n):
        """Let fixture creation and compilation settle before starting a timed stage."""
        psutil.cpu_percent()
        start = now()
        for _ in range(30):
            await asyncio.sleep(2)
            usage = psutil.cpu_percent()
            minimum = 6144 if n > 100 else 1024 if n >= 50 else 512
            if usage < 75 and psutil.virtual_memory().available >= minimum * 2**20:
                self.reserves.append(
                    dict(users=n, waitSeconds=round(now() - start, 2), hostCpu=usage)
                )
                return True
        return False

    def reset(self):
        self.delays, self.gc, self.pacing, self.connect, self.pool = [], [], [], [], []
        self.encode, self.jwt, self.auth, self.logs = [], [], [], []
        self.calls = Counter()
        self.new = 0
        self.startGC = None
        self.last = self.sample = now()
        self.initial = psutil.cpu_times()
        self.hot = 0
        self.minimum = psutil.virtual_memory().available
        self.disk = psutil.disk_io_counters()
        self.io = psutil.Process().io_counters()
        self.threads = psutil.Process().num_threads()

    def poll(self, stopped):
        t = now()
        self.delays.append(max(0, (t - self.last - 0.02) * 1000))
        self.last = t
        if t - self.sample < 0.5:
            return
        self.sample = t
        self.minimum = min(self.minimum, psutil.virtual_memory().available)
        self.threads = max(self.threads, psutil.Process().num_threads())
        cpu = psutil.cpu_times()
        total = sum(getattr(cpu, k) - getattr(self.initial, k) for k in ("user", "system", "idle"))
        self.hot = self.hot + 1 if total and (cpu.idle - self.initial.idle) / total < 0.05 else 0
        self.initial = cpu
        if self.hot >= 6:
            stopped.append("3s CPU saturation")
        if self.minimum < 384 * 2**20:
            stopped.append("RAM reserve")
        if psutil.disk_usage(os.environ["TEMP"]).free < 5 * 2**30:
            stopped.append("disk reserve")

    def finish(self, row):
        disk = psutil.disk_io_counters()
        io = psutil.Process().io_counters()
        row["profile"] = dict(
            acquireMs=stats(self.connect),
            poolGetMs=stats(self.pool),
            newPhysical=self.new,
            loopLateMs=stats(self.delays),
            gcMs=stats(self.gc),
            pacingLateMs=stats(self.pacing),
            responseEncodeMs=stats(self.encode),
            tokenDecodeMs=stats(self.jwt),
            checkoutToSessionReadMs=stats(self.auth),
            accessLogMs=stats(self.logs),
            statementClasses=dict(self.calls),
            minAvailableMiB=round(self.minimum / 2**20),
            peakThreads=self.threads,
            hostReadBytes=disk.read_bytes - self.disk.read_bytes if disk and self.disk else None,
            hostWriteBytes=disk.write_bytes - self.disk.write_bytes if disk and self.disk else None,
            processWriteBytes=io.write_bytes - self.io.write_bytes,
        )
        if row["waitingLocks"] or row["endCheckedOut"] or row["unexpected"]:
            row["stop"].append("correctness or resource check")
        if not row["requestMs"]["n"]:
            row["stop"].append("no completed requests")
        if row["requestMs"].get("p95", 0) >= 300 or any(
            x.get("p95", 0) >= 300 for x in row["endpoints"].values()
        ):
            row["stop"].append("endpoint or aggregate p95 >=300ms")
        if row["profile"]["pacingLateMs"].get("maximum", 0) > 5000:
            row["stop"].append("pacing gap >5s")
        if row["profile"]["loopLateMs"].get("maximum", 0) > 5000:
            row["stop"].append("event loop gap >5s")
        if row["sqlMs"].get("p95", 0) > 100:
            row["stop"].append("SQL p95 >100ms")
        if row["completed"] != self.expected:
            row["stop"].append("incomplete workflows")
        row["stop"] = sorted(set(row["stop"]))

    def attach(self, stack):
        from app.core.database import engine
        from app.api import deps
        from app import main
        from fastapi import routing

        core = engine.sync_engine

        def timed(obj, key, attribute):
            original = getattr(obj, key)

            def wrapped(*args, **kwargs):
                start = now()
                try:
                    return original(*args, **kwargs)
                finally:
                    getattr(self, attribute).append((now() - start) * 1000)

            stack.enter_context(patch.object(obj, key, wrapped))

        timed(core, "connect", "connect")
        timed(core.pool, "_do_get", "pool")
        timed(deps, "decode_access_token", "jwt")
        if hasattr(main, "logger"):
            timed(main.logger, "info", "logs")

        original = routing.serialize_response

        async def encode(*a, **kw):
            t = now()
            try:
                return await original(*a, **kw)
            finally:
                self.encode.append(1000 * (now() - t))

        stack.enter_context(patch.object(routing, "serialize_response", encode))
        if deps.get_current_user in main.app.dependency_overrides:
            raise RuntimeError("Unexpected auth override")

        def collector(phase, info):
            if phase == "start":
                self.startGC = now()
            elif self.startGC is not None:
                self.gc.append(1000 * (now() - self.startGC))
                self.startGC = None

        gc.callbacks.append(collector)
        stack.callback(gc.callbacks.remove, collector)

        def sql(conn, cursor, statement, parameters, ctx, many):
            q = statement.lower()
            for group in (
                "user_sessions",
                "laboratory_memberships",
                "global_patients",
                "audit_logs",
                "users",
                "laboratories",
            ):
                if group in q:
                    self.calls[group] += 1
                    return
            self.calls["other"] += 1

        def connected(*args):
            self.new += 1

        def checkout(db, record, proxy):
            record.info["sinceCheckout"] = now()

        def done(conn, cursor, statement, parameters, ctx, many):
            if "user_sessions" in statement.lower() and "sinceCheckout" in conn.info:
                self.auth.append((now() - conn.info.pop("sinceCheckout")) * 1000)

        for name, fn in (
            ("before_cursor_execute", sql),
            ("connect", connected),
            ("checkout", checkout),
            ("after_cursor_execute", done),
        ):
            event.listen(core, name, fn)
            stack.callback(event.remove, core, name, fn)


async def profile_load(kind):
    with ExitStack() as stack:
        probe = Probe(kind)
        probe.attach(stack)
        await load(kind == "endurance", probe)


if __name__ == "__main__":
    guard()
    kind = sys.argv[1]
    if not __debug__ or not os.environ["PERF_TAG"].isalnum():
        raise RuntimeError("Assertions and an unused run ID are required")
    if kind in ("paced", "endurance"):
        asyncio.run(profile_load(kind), loop_factory=asyncio.SelectorEventLoop)
    elif kind == "web":
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from release001_web import smoke

        root = Path(os.environ["PERF_RESULTS"]).resolve(strict=True)
        assert root.parent.name == "performance-002"
        os.environ.update(PERF_WEB_TEST="2", QA_FINAL_WEB="1")
        with TemporaryDirectory(prefix="aarogen-p2-browser-") as temp:
            smoke(Path(temp), root.parent.parent / "qa-final-001")
    elif kind in ("pool", "mixed"):
        from performance002_workflows import pool, mixed

        asyncio.run(pool() if kind == "pool" else mixed(), loop_factory=asyncio.SelectorEventLoop)
    elif kind in ("history", "tier2", "tier3", "paired"):
        from performance_history import run

        if kind == "tier3" and not staging_reserve():
            raise RuntimeError("Tier 3 requires an isolated staging host with sufficient reserve")
        if kind == "tier2" and psutil.virtual_memory().available < 900 * 2**20:
            raise RuntimeError("Tier 2 requires at least 900 MiB available before seeding")
        asyncio.run(
            run(tier2=kind == "tier2", tier3=kind == "tier3", membership=kind == "paired"),
            loop_factory=asyncio.SelectorEventLoop,
        )
    else:
        raise ValueError("Profile not implemented")

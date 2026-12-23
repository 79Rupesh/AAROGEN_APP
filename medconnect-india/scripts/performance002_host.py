"""Local TEST ONLY. No instrument, network, service settings or personal file access."""

from collections import defaultdict
from hashlib import sha256
import os
from pathlib import Path
import platform
import secrets
import sys
from tempfile import TemporaryDirectory
import time
from time import perf_counter as now

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend/tests"), str(ROOT / "lab-gateway")]
from performance001 import cpu, footprint, stats, write  # noqa: E402


def audit():
    mem = psutil.virtual_memory()
    p = psutil.Process()
    start = now()
    groups = defaultdict(lambda: dict(count=0, rssMiB=0, cpuSeconds=0))
    processes = {}
    for proc in psutil.process_iter(["name", "pid"]):
        with proc.oneshot():
            try:
                name = proc.name().lower().split(".")[0]
                if name.startswith("qemu"):
                    name = "emulator"
                if name not in (
                    "python",
                    "node",
                    "postgres",
                    "emulator",
                    "aarogen-desktop",
                    "chrome",
                    "msedgewebview2",
                    "redis-server",
                    "dart",
                ):
                    name = "other"
                t = proc.cpu_times()
                processes[proc] = (name, t.user + t.system)
            except psutil.Error:
                pass
    usage = psutil.cpu_percent(3)
    for proc, (name, t) in processes.items():
        try:
            value = proc.cpu_times()
            rss = proc.memory_info().rss
            groups[name]["cpuSeconds"] += round(value.user + value.system - t, 3)
            groups[name]["rssMiB"] += round(rss / 2**20, 2)
            groups[name]["count"] += 1
        except psutil.Error:
            pass
    data = dict(
        system=platform.platform(),
        physical=psutil.cpu_count(logical=False),
        logical=psutil.cpu_count(),
        totalBytes=mem.total,
        availableBytes=mem.available,
        cpuPct=usage,
        groups=dict(groups),
        sampleSeconds=round(now() - start, 2),
        selfRss=p.memory_info().rss,
        drives={d: psutil.disk_usage(d)._asdict() for d in ("C:/", "D:/")},
    )
    if (
        usage < 85
        and psutil.disk_usage(os.environ["TEMP"]).free > 5 * 2**30
        and mem.available > 480 * 2**20
    ):
        with TemporaryDirectory(prefix="aarogen-p2-disk-") as folder:
            block = secrets.token_bytes(2**20)
            path = Path(folder) / "fixture"
            times = []
            for _ in range(3):
                start = now()
                with path.open("wb") as f:
                    for _ in range(8):
                        f.write(block)
                    f.flush()
                    os.fsync(f.fileno())
                times.append(8 / (now() - start))
            data["sequential8MiBWriteMiBps"] = stats(times)
    write("host", data)


def gateway():
    from aarogen_gateway.delivery import Outbox
    from aarogen_gateway.protocol import parse
    from aarogen_gateway.simulator import message

    for count in (100, 500, 1000):
        if psutil.cpu_percent(2) >= 85 or psutil.virtual_memory().available < 500 * 2**20:
            raise RuntimeError("Insufficient reserve for next batch")
        with TemporaryDirectory(prefix="aarogen-p2-gw-") as folder:
            key = secrets.token_bytes(32)

            def reopen():
                return Outbox(Path(folder), key, "TEST ONLY", capacity=count)

            q = reopen()
            start, core = now(), cpu()
            before = footprint()
            peak = before["rssMiB"]
            readings = defaultdict(list)
            high = 0

            def timed(name, fn, *args):
                nonlocal peak, high
                tick = now()
                answer = fn(*args)
                readings[name].append(1000 * (now() - tick))
                if len(readings[name]) % 50 == 0:
                    peak = max(peak, footprint()["rssMiB"])
                    high = high + 1 if psutil.cpu_percent() >= 95 else 0
                    if high >= 5 or psutil.virtual_memory().available < 384 * 2**20:
                        raise RuntimeError("Resource stop")
                return answer

            frames = [message() for _ in range(count)]
            expected = {sha256(m).hexdigest(): m for m in frames}
            assert len(expected) == count
            # Reverse input order. ACK only the corresponding immutable message.
            for raw in reversed(frames):
                assert timed("insert", q.enqueue, raw) == "PENDING"
                assert timed("duplicate", q.enqueue, raw) == "DUPLICATE"
            assert q.stats() == {"PENDING": count}
            clock = int(time.time())
            abandoned = q.claim(clock)
            q = timed("restart", reopen)
            seen = set()
            retry = None
            for i in range(count + 1):
                digest, raw, lease, depth, attempts = timed("claim", q.claim, clock + 61 + i)
                assert (
                    raw == expected[digest] and parse(raw).digest == digest and digest not in seen
                )
                if i == 0:
                    assert digest == abandoned[0] and attempts == 1
                    retry = digest
                    q.finish(digest, lease, "RETRY", clock + 61 + count)
                    continue
                if digest == retry:
                    assert attempts == 2 and i == count
                timed("ack", q.finish, digest, lease, "ACK", 0, b"TEST ONLY")
                seen.add(digest)
            assert seen == set(expected) and reopen().stats() == {"ACK": count}
            elapsed = now() - start
            write(
                "batch" + str(count),
                dict(
                    input=count,
                    ack=len(seen),
                    peakDepth=count,
                    elapsed=round(elapsed, 3),
                    messagesPerSecond=round(count / elapsed, 3),
                    duplicates=count,
                    abandonedRecovered=1,
                    retries=1,
                    bytes=q.path.stat().st_size,
                    processCpuSeconds=round(cpu() - core, 3),
                    peakRssMiB=peak,
                    before=before,
                    after=footprint(),
                    ms={k: stats(v) for k, v in readings.items()},
                ),
            )


if __name__ == "__main__":
    if not __debug__ or Path(os.environ["PERF_RESULTS"]).resolve().parent.name != "performance-002":
        raise RuntimeError("Disposable output and assertions required")
    {"audit": audit, "gateway": gateway}[sys.argv[1]]()

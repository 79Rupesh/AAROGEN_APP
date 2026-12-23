"""TEST ONLY microbenchmarks. No server, provider network or physical equipment."""

# ruff: noqa: E402
# Set the disposable configuration before any application imports.
from collections import defaultdict
import os
from pathlib import Path
from secrets import token_bytes, token_hex
import sys
import tempfile
import time
from time import perf_counter as now
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests"), str(ROOT / "lab-gateway")]
os.environ.update(
    ENVIRONMENT="testing",
    INTEGRATION_JOB="TEST_ONLY",
    NOTICE_DELIVERY_MODE="synthetic",
    DATABASE_URL="postgresql+psycopg://test_only@127.0.0.1:1/test_only",
    SECRET_KEY=token_hex(36),
    OTP_PEPPER=token_hex(36),
    SMS_PROVIDER="mock",
    EMAIL_PROVIDER="mock",
)
from performance001 import cpu, footprint, stats, write
from vault_fixtures import synthetic_pdf, services
from app.core.crypto import generate_ed25519_keypair, sign_report_ed25519, verify_report_ed25519
from app.phr.vault import DocumentBinding, sha
from app.services.provider_readiness import worker_transport, payload
from aarogen_gateway.delivery import Outbox
from aarogen_gateway.simulator import message
from aarogen_gateway.protocol import parse

times = defaultdict(list)


def measure(label, fn, *args, **kwargs):
    tick = now()
    result = fn(*args, **kwargs)
    times[label].append((now() - tick) * 1000)
    return result


def main():
    start = now()
    core = cpu()
    evidence = {"before": footprint()}
    key = token_bytes(32)
    with tempfile.TemporaryDirectory(prefix="aarogen-perf-sim-") as folder:
        data = Path(folder)
        q = Outbox(data, key, "TEST ONLY")
        messages = [message() for _ in range(64)]
        for m in messages:
            assert measure("enqueue", q.enqueue, m) == "PENDING"
            assert measure("duplicate", q.enqueue, m) == "DUPLICATE"
        assert q.stats() == {"PENDING": 64}
        for m in messages * 16:
            measure("parse", parse, m)
        q = measure("queueReopen", Outbox, data, key, "TEST ONLY")
        seen = set()
        for i in range(64):
            digest, raw, lease, *_ = measure("claim", q.claim, int(time.time()))
            assert digest not in seen and raw in messages and parse(raw).digest == digest
            seen.add(digest)
            measure("localAckWrite", q.finish, digest, lease, "ACK", 0, b"TEST ONLY")
        assert q.stats() == {"ACK": 64}
        evidence["outbox"] = dict(q.stats(), bytes=q.path.stat().st_size, peak=64)
    adapter = worker_transport()
    for n in range(300):
        params = dict(
            target=uuid4(),
            payload=payload(uuid4(), "hi" if n % 2 else "en"),
            idempotency=uuid4(),
            channel=("sms", "push", "email")[n % 3],
        )
        result = measure(params["channel"], adapter.submit, **params)
        assert result == adapter.submit(**params)
    v = services().vault
    private, public = generate_ed25519_keypair()
    tenant = uuid4()
    for i in range(7):
        doc = measure("pdf", synthetic_pdf, "TEST ONLY", 1024 * 1024)
        sig = measure("sign", sign_report_ed25519, doc, private)
        assert measure("verifySignature", verify_report_ed25519, doc, sig, public)
        assert not verify_report_ed25519(doc + b"!", sig, public)
        binding = DocumentBinding(
            tenant,
            uuid4(),
            uuid4(),
            uuid4(),
            1,
            "PATIENT_UPLOADED",
            "application/pdf",
            len(doc),
            sha(doc),
        )
        env, cipher = measure("vaultSeal", v.seal, binding, doc)
        store = v.store_for(tenant)
        measure("storePut", store.put, env.key, cipher)
        for _ in range(5):
            assert measure("vaultOpen", v.open, env) == doc
        assert measure("storeRead", v.ciphertext, env, store) == cipher
        store.purge(env.key)
    evidence.update(
        pdfBytes=len(doc),
        cipherBytes=len(cipher),
        timingsMs={k: stats(a) for k, a in times.items()},
        after=footprint(),
        seconds=round(now() - start, 3),
        coreSeconds=round(cpu() - core, 3),
    )
    write("components", evidence)
    print("TEST ONLY component checks complete", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Component verification requires assertions")
    main()

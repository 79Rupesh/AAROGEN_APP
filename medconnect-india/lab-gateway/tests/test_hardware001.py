"""HARDWARE-001 synthetic-only parser and local transport acceptance."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import os
import time
import tracemalloc
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aarogen_gateway import identity
from aarogen_gateway.delivery import MAX_ATTEMPTS, Outbox, Scope, Worker, content
from aarogen_gateway.protocol import PROFILES, ORDERED, parse
from aarogen_gateway.simulator import fixtures, message


@pytest.mark.parametrize("profile", list(PROFILES))
def test_corpus(profile):
    corpus = fixtures(profile)
    assert corpus == fixtures(profile)
    first = parse(corpus["valid"])
    assert first == parse(corpus["duplicate"])
    conflict = parse(corpus["conflict"])
    assert conflict.external == first.external and conflict.digest != first.digest
    for bad in [corpus["malformed"], corpus["valid"].replace(b"|11|", b"|1e3|"),
                corpus["valid"].replace(b"|11|", b"|11.0000000|"),
                corpus["valid"].replace(b"|11|", b"| 11|"), corpus["valid"]+b"\rNTE|x",
                corpus["valid"].replace(b"|AAAA",b"|"), None, b"\x80"]:
        with pytest.raises(ValueError):
            parse(bad)
    if profile in ORDERED:
        order = uuid4()
        raw = message(order=order,profile=profile,readings=[("FIXTURE","-0.010000","TEST")])
        frame = parse(raw)
        assert frame.order == order
        assert frame.readings[0].source_status == "F" and frame.readings[0].raw == "-0.010000"
        for invalid in [raw.replace(str(order).encode(), b"bad"),raw.replace(b"|F\r",b"|P\r"),
                        raw.replace(b"|F\r",b"\r"),raw.replace(b"|TEST|F",b"||F")]:
            with pytest.raises(ValueError):
                parse(invalid)


def test_backoff_and_operator_hold(tmp_path):
    key, store = os.urandom(32),tmp_path/"out"
    scope = Scope(uuid4(),uuid4(),uuid4(),uuid4())
    def reopen():
        worker = Worker(Outbox(store,key,scope.route),scope,Ed25519PrivateKey.generate(),
                        Ed25519PrivateKey.generate().public_key(),10240)
        worker.post = lambda *_: (_ for _ in ()).throw(TimeoutError())
        return worker
    raw = message()
    worker = reopen()
    worker.queue.enqueue(raw)
    now = 1
    for i in range(MAX_ATTEMPTS):
        assert reopen().step(now) == ("HELD" if i+1==MAX_ATTEMPTS else "RETRY")
        assert reopen().step(now+1)=="IDLE"
        now+=2**(i+1)
    q = reopen().queue
    assert q.claim(99999) is None
    [entry] = q.exceptions()
    assert entry["attempts"]==MAX_ATTEMPTS and entry["detail"]=="RETRY_LIMIT"
    q.retry_held(entry["digest"])
    claim = q.claim(100000)
    assert claim[1] == raw
    retry = q.claim(100061)
    with pytest.raises(RuntimeError):
        q.finish(claim[0],claim[2],"RETRY",0)
    assert retry[2] != claim[2]
    assert q.enqueue(b"bad")=="INVALID"
    with pytest.raises(ValueError):
        q.retry_held(sha256(b"bad").hexdigest())


def test_crash_ceiling(tmp_path):
    q = Outbox(tmp_path/"box",os.urandom(32),"TEST ONLY")
    q.enqueue(message())
    for i in range(MAX_ATTEMPTS):
        assert q.claim(i*60)
    assert q.claim(MAX_ATTEMPTS*60) is None
    assert q.stats()=={"HELD":1}


@pytest.mark.skipif(os.name!="nt",reason="Windows user DPAPI required")
def test_rotation(tmp_path):
    old = Scope(uuid4(),uuid4(),uuid4(),uuid4())
    new = Scope(old.lab,old.site,old.gateway,uuid4())
    initial=identity.Identity.generate()
    identity.save(tmp_path,old,initial)
    box=tmp_path/"box"
    q=Outbox(box,initial.queue_key,old.route)
    raw=message()
    q.enqueue(raw)
    with pytest.raises(ValueError):
        identity.rotate(tmp_path,old,new,initial.key)
    fresh=identity.rotate(tmp_path,old,new,Ed25519PrivateKey.generate())
    assert initial.queue_key==fresh.queue_key==identity.load(tmp_path,old).queue_key
    assert Outbox(box,fresh.queue_key,new.route).claim(1)[1]==raw


def test_reliability(tmp_path):
    scope = Scope(uuid4(),uuid4(),uuid4(),uuid4())
    key = os.urandom(32)
    server = Ed25519PrivateKey.generate()
    device = Ed25519PrivateKey.generate()
    directory=tmp_path/"queue"
    queue=Outbox(directory,key,scope.route,32)
    frames=[message(external=f"{i:032X}",stamp=1700000000) for i in range(32)]
    seen=set()
    def send(body, headers):
        import json
        frame = parse(json.loads(body)["frame"].encode())
        duplicate = frame.digest in seen
        seen.add(frame.digest)
        if not duplicate:
            raise TimeoutError("TEST ONLY response loss")
        ack=dict(gateway=str(scope.gateway),external=frame.external,digest=frame.digest,outcome="DUPLICATE")
        ack["proof"]=server.sign(b"G2-ACK"+content(ack)).hex()
        return 200,content(ack)
    def work(at):
        w=Worker(Outbox(directory,key,scope.route,32),scope,device,server.public_key(),10102)
        w.post=send
        return w.step(at)
    before=queue.path.stat().st_size
    tracemalloc.start()
    start=time.perf_counter_ns()
    for data in frames:
        assert queue.enqueue(data)=="PENDING"
        assert queue.enqueue(data)=="DUPLICATE"
    enqueued=time.perf_counter_ns()
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(work,[1]*32))==["RETRY"]*32
        assert queue.stats()=={"PENDING":32}
        assert list(pool.map(work,[3]*32))==["ACK"]*32
    end=time.perf_counter_ns()
    peak=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert len(seen)==32 and queue.stats()=={"ACK":32}
    assert all(raw not in Path(queue.path).read_bytes() for raw in frames)
    print("TEST ONLY depth=32 workers=4 commits=32 lost=32 duplicate_acks=32",
          "enqueue_pair_ms",round((enqueued-start)/32e6,2),"two_pass_ms",round((end-enqueued)/1e6,2),
          "peak_python_bytes",peak,"db_growth_bytes",queue.path.stat().st_size-before)

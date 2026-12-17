"""TEST ONLY. Synthetic, no network."""
from concurrent.futures import ThreadPoolExecutor
import os
import sqlite3
from uuid import uuid4

import pytest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aarogen_gateway.protocol import parse
from aarogen_gateway.delivery import Outbox, Scope, Worker, content
from aarogen_gateway.simulator import message


@pytest.mark.parametrize("profile",["ASTM-TEST-1","HL7-TEST-1"])
def test_profiles(profile):
    raw=message(profile=profile,readings=[("A","11",None),("B","11","TEST")])
    readings=parse(raw).readings
    assert len(readings)==2 and readings[0].unit is None and readings[1].unit=="TEST"
    for invalid in [raw[:-1],raw+b"\x00",b"a"*4097,b"\xff",raw.replace(b"TEST ONLY",b"NO"),
                    raw.replace(b"|B|",b"|A|"),raw.replace(b"|11|",b"|NaN|"),
                    raw.replace(b"|11|",b"||"),raw.replace(b"-TEST-1",b"-TEST-2"),
                    raw.replace(b"BAR-",b"file:///"),b"\r"*20]:
        with pytest.raises(ValueError):
            parse(invalid)


@pytest.fixture
def setup(tmp_path):
    folder=tmp_path/"private"
    scope=Scope(uuid4(),uuid4(),uuid4(),uuid4())
    key=os.urandom(32)
    server=Ed25519PrivateKey.generate()
    def connect():
        return Worker(Outbox(folder,key,scope.route,2),scope,Ed25519PrivateKey.generate(),server.public_key(),12810)
    return connect,server


def test_restart_corruption_and_limits(setup):
    connect,_=setup
    q=connect().queue
    raw=message()
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(q.enqueue,[raw]*4)).count("PENDING")==1
    assert q.enqueue(b"malformed")=="INVALID"
    with pytest.raises(BufferError):
        q.enqueue(message())
    with pytest.raises(ValueError):
        q.enqueue(b"*"*4097)
    assert b"BAR-" not in q.path.read_bytes() and b"malformed" not in q.path.read_bytes()
    assert q.claim(1)
    q=connect().queue
    assert q.claim(10) is None and q.claim(61)[-1]==1
    with pytest.raises(InvalidTag):
        Outbox(q.path.parent,os.urandom(32),q.route)
    with q.transaction() as db:
        db.execute("UPDATE outbox SET sealed=randomblob(96)")
    with pytest.raises(InvalidTag):
        q.claim(122)
    assert q.stats()=={"INVALID":1,"INFLIGHT":1}


def test_interrupted_untrusted_ack_revocation_recovery(setup):
    connect,key=setup
    raw=message()
    f=parse(raw)
    worker=connect()
    worker.queue.enqueue(raw)
    worker.post=lambda *_: (_ for _ in ()).throw(TimeoutError())
    assert worker.step(1)=="RETRY"
    worker=connect()
    assert worker.step(2)=="IDLE"
    worker.post=lambda *_:(200,b"{}")
    assert worker.step(4)=="RETRY"
    worker.post=lambda *_:(401,b"")
    assert worker.step(9)=="BLOCKED"
    with pytest.raises(PermissionError):
        connect().step(30)
    worker.queue.resume_after_rotation()
    ack=dict(gateway=str(worker.scope.gateway),external=f.external,digest=f.digest,outcome="DUPLICATE")
    ack["proof"]=key.sign(b"G2-ACK"+content(ack)).hex()
    worker.post=lambda *_:(200,content(ack))
    assert worker.step(40)=="ACK"
    assert connect().step(90)=="IDLE"
    with worker.queue.transaction() as db:
        assert db.execute("SELECT sealed IS NULL AND ack IS NOT NULL FROM outbox").fetchone()==(1,)
    with pytest.raises(ValueError):
        Worker(worker.queue,worker.scope,worker.key,worker.ack,"https://example.invalid")


def test_io_failure_rolls_back(setup,monkeypatch):
    connect,_=setup
    queue=connect().queue
    def full(*args):
        raise sqlite3.OperationalError("disk full")
    monkeypatch.setattr(queue,"log",full)
    with pytest.raises(sqlite3.OperationalError):
        queue.enqueue(message())
    assert queue.stats()=={}
    queue.path.write_bytes(b"TEST ONLY damaged"*80)
    with pytest.raises(sqlite3.DatabaseError):
        connect()


@pytest.mark.skipif(os.name!="nt",reason="Windows current-user DPAPI required")
def test_current_user_key_restart_and_scope(tmp_path):
    from aarogen_gateway.identity import Identity,save,load
    scope=Scope(uuid4(),uuid4(),uuid4(),uuid4())
    generated=Identity.generate()
    save(tmp_path,scope,generated)
    with pytest.raises(FileExistsError):
        save(tmp_path,scope,generated)
    envelope=next(tmp_path.glob("*.dpapi")).read_bytes()
    assert generated.queue_key not in envelope and generated.key.private_bytes_raw() not in envelope
    loaded=load(tmp_path,scope)
    assert loaded.queue_key==generated.queue_key
    generated.key.public_key().verify(loaded.key.sign(b"TEST ONLY"),b"TEST ONLY")
    with pytest.raises(OSError):
        load(tmp_path,Scope(scope.lab,uuid4(),scope.gateway,scope.credential))

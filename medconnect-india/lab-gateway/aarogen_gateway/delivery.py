"""TEST ONLY durable outbound delivery. No listeners, automatic recovery deletes or device control."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import UUID, uuid4

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .protocol import MAX_FRAME, parse

# Automatic attempts per operation, including interrupted leases. A held
# ciphertext can only be requeued by an explicit local operator decision.
MAX_ATTEMPTS = 8


@dataclass(frozen=True)
class Scope:
    lab: UUID
    site: UUID
    gateway: UUID
    credential: UUID

    def __post_init__(self):
        for value in (self.lab, self.site, self.gateway, self.credential):
            if not isinstance(value, UUID):
                raise ValueError("Invalid scope")

    @property
    def route(self):
        return f"/api/v1/lab-booking/labs/{self.lab}/branches/{self.site}/gateway/{self.gateway}/frames"


def content(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Ambiguous acknowledgement")
    return obj


def signed(route, credential, timestamp, body):
    return f"G2\nPOST\n{route}\n{credential}\n{timestamp}\n".encode() + hashlib.sha256(body).digest()


class Outbox:
    """Use a private directory. Caller supplies independent key material from a protected store."""

    def __init__(self, folder: Path, key: bytes, route: str, capacity=256):
        if type(capacity) is not int or not 1 <= capacity <= 10000 or len(key) != 32:
            raise ValueError("Invalid queue configuration")
        folder.mkdir(mode=0o700, exist_ok=True)
        if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
            raise ValueError("Unsafe outbox")
        if os.name != "nt" and (folder.stat().st_mode & 0o077 or folder.stat().st_uid != os.getuid()):
            raise PermissionError("Private queue directory required")
        self.path = folder / "outbox.sqlite3"
        if self.path.is_symlink() or (self.path.exists() and self.path.stat().st_nlink != 1):
            raise ValueError("Unsafe queue")
        self.box, self.route, self.capacity = AESGCM(key), route, capacity
        with self.transaction() as con:
            if con.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise sqlite3.DatabaseError("Queue integrity failure")
            con.execute("""CREATE TABLE IF NOT EXISTS outbox(
              digest TEXT PRIMARY KEY, sealed BLOB, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
              due INTEGER NOT NULL DEFAULT 0, lease TEXT, detail TEXT, created INTEGER, ack BLOB)""")
            con.execute("CREATE TABLE IF NOT EXISTS log(at INTEGER, digest TEXT, event TEXT)")
            con.execute("CREATE TABLE IF NOT EXISTS binding(id INTEGER PRIMARY KEY, sealed BLOB)")
            check = con.execute("SELECT sealed FROM binding WHERE id=1").fetchone()
            if check:
                self.open(check[0], "binding")
            else:
                con.execute("INSERT INTO binding VALUES(1,?)", (self.seal(b"G2", "binding"),))

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=3, isolation_level=None)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()

    def seal(self, raw, digest):
        nonce = os.urandom(12)
        return nonce + self.box.encrypt(nonce, raw, (self.route + digest).encode())

    def open(self, blob, digest):
        return self.box.decrypt(blob[:12], blob[12:], (self.route + digest).encode())

    def log(self, db, digest, event):
        db.execute("INSERT INTO log VALUES(unixepoch(),?,?)", (digest, event))
        db.execute("DELETE FROM log WHERE rowid <= (SELECT max(rowid)-4096 FROM log)")

    def enqueue(self, raw):
        if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_FRAME:
            raise ValueError("Frame size rejected")
        digest = hashlib.sha256(raw).hexdigest()
        state, detail = "PENDING", None
        try:
            parse(raw)
        except ValueError as exc:
            state, detail = "INVALID", str(exc)
        with self.transaction() as db:
            db.execute("DELETE FROM outbox WHERE state='ACK' AND created<unixepoch()-86400")
            db.execute("""DELETE FROM outbox WHERE rowid IN (SELECT rowid FROM outbox
                       WHERE state='ACK' ORDER BY rowid DESC LIMIT -1 OFFSET ?)""",(self.capacity,))
            if db.execute("SELECT 1 FROM outbox WHERE digest=?", (digest,)).fetchone():
                self.log(db, digest, "LOCAL_DUPLICATE")
                return "DUPLICATE"
            if db.execute("SELECT count(*) FROM outbox WHERE state<>'ACK'").fetchone()[0] >= self.capacity:
                raise BufferError("Queue full. Stop intake")
            db.execute("""INSERT INTO outbox(digest,sealed,state,detail,created) VALUES(?,?,?,?,unixepoch())""",
                       (digest, self.seal(raw, digest), state, detail))
            self.log(db, digest, state)
        return state

    def stats(self):
        with self.transaction() as db:
            return dict(db.execute("SELECT state,count(*) FROM outbox GROUP BY state"))

    def claim(self, now):
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM outbox WHERE state='BLOCKED'").fetchone():
                raise PermissionError("Credential blocked. Operator intervention required")
            exhausted = db.execute("""UPDATE outbox SET state='HELD',detail='RETRY_LIMIT',lease=NULL
                WHERE state IN ('PENDING','INFLIGHT') AND due<=? AND attempts>=?
                RETURNING digest""", (now,MAX_ATTEMPTS)).fetchall()
            for (digest,) in exhausted:
                self.log(db,digest,"RETRY_LIMIT")
            row = db.execute("""SELECT digest,sealed,attempts FROM outbox WHERE state IN ('PENDING','INFLIGHT')
                                AND due<=? ORDER BY rowid LIMIT 1""", (now,)).fetchone()
            if not row:
                return
            digest, blob, attempts = row
            raw = self.open(blob, digest)
            if parse(raw).digest != digest:
                raise ValueError("Queue digest mismatch")
            lease = uuid4().hex
            db.execute("UPDATE outbox SET state='INFLIGHT',attempts=attempts+1,due=?,lease=? WHERE digest=?",
                       (now+60, lease, digest))
            self.log(db, digest, "ATTEMPT")
            counts = db.execute("""SELECT count(*),count(*) FILTER(WHERE detail='RETRY')
                                   FROM outbox WHERE state IN ('PENDING','INFLIGHT')""").fetchone()
            return digest, raw, lease, counts, attempts

    def finish(self, digest, lease, status, due, ack=None):
        if status not in {"ACK","BLOCKED","RETRY","HELD"} or (status=="ACK") != bool(ack):
            raise ValueError("Invalid delivery transition")
        with self.transaction() as db:
            if db.execute("""UPDATE outbox SET state=?,detail=?,due=?,lease=NULL,ack=?,
                sealed=CASE WHEN ?='ACK' THEN NULL ELSE sealed END WHERE digest=? AND lease=? AND state='INFLIGHT'""",
                ("PENDING" if status == "RETRY" else status,"RETRY_LIMIT" if status=="HELD" else status,
                 due,ack,status,digest,lease)).rowcount != 1:
                raise RuntimeError("Lost delivery lease")
            self.log(db,digest,status)

    def resume_after_rotation(self):
        with self.transaction() as db:
            db.execute("UPDATE outbox SET state='PENDING',due=0,attempts=0,detail=NULL WHERE state='BLOCKED'")
            self.log(db, None, "OPERATOR_RESUME")

    def exceptions(self):
        with self.transaction() as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("""SELECT digest,state,attempts,detail,created
                FROM outbox WHERE state IN ('HELD','INVALID','BLOCKED') ORDER BY rowid LIMIT 100""")]

    def retry_held(self, digest):
        with self.transaction() as db:
            if db.execute("""UPDATE outbox SET state='PENDING',due=0,attempts=0,detail=NULL
                    WHERE digest=? AND state='HELD' AND sealed IS NOT NULL""",(digest,)).rowcount != 1:
                raise ValueError("Held transport operation required")
            self.log(db,digest,"OPERATOR_RETRY")


class Worker:
    def __init__(self, queue, scope, machine_key, ack_public, port: int, *, test_ca=None):
        if type(port) is not int or not 1024 <= port <= 65535 or queue.route != scope.route:
            raise ValueError("Loopback TEST ONLY scope required")
        self.origin = f"http://127.0.0.1:{port}"
        self.verify = True
        if test_ca is not None:
            import ssl
            if port != 18443:
                raise ValueError("Unexpected HTTPS port")
            self.verify = ssl.create_default_context(cafile=str(test_ca))
            self.origin = "https://127.0.0.1:18443"
        self.queue, self.scope, self.key, self.ack = queue, scope, machine_key, ack_public

    def request(self, raw, counts, now):
        body = content({"frame":raw.decode("ascii"),"pending":counts[0],"failures":counts[1]})
        credential = str(self.scope.credential)
        proof = self.key.sign(signed(self.scope.route, credential, now, body))
        return body, {"Content-Type":"application/json","X-G2-Credential":credential,
                      "X-G2-Time":str(now),"X-G2-Proof":proof.hex()}

    def post(self, body, headers):
        with httpx.Client(verify=self.verify,timeout=httpx.Timeout(8,connect=3),trust_env=False,
                          follow_redirects=False) as client:
            with client.stream("POST", self.origin + self.scope.route, content=body, headers=headers) as res:
                if res.status_code != 200:
                    return res.status_code, b""
                data = bytearray()
                for chunk in res.iter_raw(chunk_size=1024):
                    data.extend(chunk)
                    if len(data)>2048:
                        raise ValueError("Invalid acknowledgment")
                return res.status_code, bytes(data)

    def step(self, now=None):
        now = int(time.time()) if now is None else now
        item = self.queue.claim(now)
        if not item:
            return "IDLE"
        digest, raw, lease, counts, attempts = item
        status, ack = "RETRY", None
        try:
            body, headers = self.request(raw, counts, now)
            code, data = self.post(body,headers)
            if code in (401,403):
                status="BLOCKED"
            elif code==200:
                receipt=json.loads(data,object_pairs_hook=_unique)
                if not isinstance(receipt, dict) or set(receipt) != {"proof","digest","external","gateway","outcome"}:
                    raise ValueError("Invalid acknowledgment")
                proof = bytes.fromhex(receipt.pop("proof"))
                self.ack.verify(proof, b"G2-ACK"+content(receipt))
                if (receipt["digest"] == digest and receipt["external"] == parse(raw).external
                        and receipt["gateway"] == str(self.scope.gateway)
                        and receipt["outcome"] in {"STAGED","DUPLICATE","QUARANTINED"}):
                    status,ack="ACK",self.queue.seal(data,digest)
        except (httpx.HTTPError, OSError, InvalidSignature, ValueError, KeyError, AttributeError, TypeError, RecursionError):
            pass
        if status=="RETRY" and attempts+1>=MAX_ATTEMPTS:
            status="HELD"
        self.queue.finish(digest,lease,status,now+min(300,2**min(attempts+1,9)),ack)
        return status

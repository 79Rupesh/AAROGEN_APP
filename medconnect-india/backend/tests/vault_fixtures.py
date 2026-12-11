"""Isolated doubles. No network access, scanner or persistent key material."""

import base64
import os
import secrets
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from threading import Lock
from types import SimpleNamespace
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token
from app.models.auth import UserSession
from app.phr import storage
from app.phr.app import create_phr_app
from app.phr.models import ensure_phr_schema
from app.phr.object_store import check_key
from app.phr.scanning import Verdict
from app.phr.vault import Vault, sha


class MemoryStore:
    def __init__(self, tenant):
        self.tenant = tenant
        self.objects: dict[str, bytes] = {}
        self.failure = ""
        self.on_read = None

    def put(self, key, ciphertext):
        check_key(self.tenant, key)
        if self.objects.setdefault(key, ciphertext) != ciphertext:
            raise ValueError("Immutable object")
        if self.failure == "put":
            raise TimeoutError()

    def read(self, key, size, digest):
        check_key(self.tenant, key)
        if self.on_read:
            self.on_read()
        if self.failure == "read":
            raise TimeoutError()
        blob = self.objects[key]
        if len(blob) != size or sha(blob) != digest:
            raise ValueError("Corrupt object")
        return blob

    def purge(self, key):
        check_key(self.tenant, key)
        if self.failure == "purge":
            raise TimeoutError()
        self.objects.pop(key, None)


class MockKMS:
    def __init__(self):
        self.current = defaultdict(lambda: 1)
        self.keys: dict[tuple[UUID, int], bytes] = {}
        self.revoked: set[tuple[UUID, int]] = set()
        self.timeout = False
        self.issued: set[tuple[UUID, int]] = set()
        self.lock = Lock()

    def wrap(self, tenant, context, dek):
        if self.timeout:
            raise TimeoutError()
        version = self.current[tenant]
        ref = (tenant, version)
        if ref in self.revoked:
            raise PermissionError()
        with self.lock:
            if ref not in self.keys:
                if ref in self.issued:
                    raise KeyError("Previously issued key version is missing")
                self.keys[ref] = AESGCM.generate_key(bit_length=256)
                self.issued.add(ref)
            key = self.keys[ref]
        nonce = secrets.token_bytes(12)
        blob = nonce + AESGCM(key).encrypt(nonce, dek, context.encode())
        return {"v": version, "blob": base64.b64encode(blob).decode()}

    def unwrap(self, tenant, context, capsule):
        if self.timeout:
            raise TimeoutError()
        ref = (tenant, capsule["v"])
        if ref in self.revoked:
            raise PermissionError()
        blob = base64.b64decode(capsule["blob"], validate=True)
        return AESGCM(self.keys[ref]).decrypt(blob[:12], blob[12:], context.encode())


def synthetic_pdf(label="Synthetic document", padding=0):
    from io import BytesIO
    from reportlab.pdfgen.canvas import Canvas

    buffer = BytesIO()
    canvas = Canvas(buffer, invariant=1, pageCompression=0)
    canvas.drawString(72, 720, label)
    if padding:
        canvas.addLiteral("%" + "A" * padding)
    canvas.save()
    return buffer.getvalue()


def services():
    stores = {}

    def store_for(tenant):
        return stores.setdefault(tenant, MemoryStore(tenant))

    def scanner(data):
        return (
            Verdict.INFECTED
            if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in data
            else Verdict.CLEAN
        )

    kms = MockKMS()
    return SimpleNamespace(
        vault=Vault(store_for, kms, scanner, retention=timedelta(0)),
        kms=kms,
        stores=stores,
    )


async def headers(s, user):
    row = UserSession(
        user_id=user.id,
        session_token_hash=secrets.token_hex(32),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    s.add(row)
    await s.flush()
    token = create_access_token(str(user.id), {"session_id": str(row.id)})
    return {"Authorization": "Bearer " + token}


def disposable_urls():
    admin = os.environ.get("VAULT_TEST_ADMIN_URL")
    if not admin:
        pytest.skip("Use run_parity.py --vault002 for isolated PostgreSQL")
    writer = os.environ["DATABASE_URL"]
    if (
        any(
            make_url(url).host != "127.0.0.1"
            or make_url(url).database != "aarogen_auth004_test"
            for url in (writer, admin)
        )
        or make_url(admin).port != make_url(writer).port
    ):
        raise ValueError("Disposable vault runner required")
    return writer, admin


@pytest_asyncio.fixture
async def vault_env(monkeypatch, tmp_path):
    writer, admin = disposable_urls()
    monkeypatch.setattr(storage, "PHR_STORAGE_ROOT", tmp_path / "legacy")
    svc = services()
    ae = create_async_engine(admin)
    engine = create_async_engine(writer, pool_size=6, max_overflow=6)
    try:
        await ensure_phr_schema(ae)
        sf = async_sessionmaker(
            bind=engine, class_=AsyncSession, expire_on_commit=False
        )
        app = create_phr_app(sf, vault=svc.vault)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://phr.invalid"
        ) as client:
            yield SimpleNamespace(
                client=client, sf=sf, svc=svc, admin_engine=ae, writer=writer, app=app
            )
    finally:
        await ae.dispose()
        await engine.dispose()

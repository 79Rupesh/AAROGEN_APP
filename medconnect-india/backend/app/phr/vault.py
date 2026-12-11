"""VAULT-002 immutable envelope, ciphertext-only backup and recovery operations."""

import base64
from dataclasses import dataclass, replace
from datetime import timedelta
import hashlib
import json
import secrets
from typing import Callable
from uuid import UUID

from app.core.crypto import decrypt_aes_gcm, encrypt_aes_gcm, generate_symmetric_dek
from app.phr.file_validation import inspect_upload
from app.phr.kms import KeyManager
from app.phr.object_store import ObjectStore, check_key, namespace
from app.phr.scanning import Scanner
from app.phr.storage import MAX_UPLOAD_BYTES, validate_upload_bytes


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class DocumentBinding:
    tenant: UUID
    patient: UUID
    document: UUID
    record: UUID
    version: int
    provenance: str
    mime: str
    size: int
    digest: str

    def aad(self, key: str) -> bytes:
        check_key(self.tenant, key)
        return json.dumps(
            [
                "AAROGEN/VAULT-002/AES-256-GCM",
                key,
                str(self.tenant),
                str(self.patient),
                str(self.document),
                str(self.record),
                self.version,
                self.provenance,
                self.mime,
                self.size,
                self.digest,
            ],
            separators=(",", ":"),
        ).encode("ascii")


@dataclass(frozen=True)
class Envelope:
    binding: DocumentBinding
    key: str
    nonce: str
    capsule: dict
    cipher_digest: str


@dataclass(frozen=True)
class Vault:
    store_for: Callable[[UUID], ObjectStore]
    kms: KeyManager
    scanner: Scanner | None = None
    max_bytes: int = MAX_UPLOAD_BYTES
    retention: timedelta = timedelta(days=30)

    def __post_init__(self) -> None:
        if not 0 < self.max_bytes <= 64 << 20 or self.retention < timedelta(0):
            raise ValueError("Invalid vault policy")

    def seal(self, binding: DocumentBinding, data: bytes) -> tuple[Envelope, bytes]:
        if (
            binding.size != len(data)
            or validate_upload_bytes(binding.mime, data, self.max_bytes)
            != binding.digest
        ):
            raise ValueError("Invalid document metadata")
        inspect_upload(binding.mime, data)
        key = f"vault2/{namespace(binding.tenant)}/{secrets.token_hex(24)}"
        aad = binding.aad(key)
        dek = generate_symmetric_dek()
        capsule = self.kms.wrap(binding.tenant, sha(aad), dek)
        encrypted = encrypt_aes_gcm(data, dek, aad)
        blob = base64.b64decode(encrypted["ciphertext"], validate=True)
        return Envelope(binding, key, encrypted["nonce"], capsule, sha(blob)), blob

    def verify(self, env: Envelope, blob: bytes) -> bytes:
        b = env.binding
        aad = b.aad(env.key)
        if (
            not 0 < b.size <= self.max_bytes
            or len(blob) != b.size + 16
            or sha(blob) != env.cipher_digest
        ):
            raise ValueError("Ciphertext integrity failure")
        if len(base64.b64decode(env.nonce, validate=True)) != 12:
            raise ValueError("Malformed nonce")
        dek = self.kms.unwrap(b.tenant, sha(aad), env.capsule)
        if len(dek) != 32:
            raise ValueError("Invalid data key")
        plaintext = decrypt_aes_gcm(
            base64.b64encode(blob).decode("ascii"), env.nonce, dek, aad
        )
        if (
            len(plaintext) != b.size
            or validate_upload_bytes(b.mime, plaintext, self.max_bytes) != b.digest
        ):
            raise ValueError("Plaintext integrity failure")
        return plaintext

    def ciphertext(self, env: Envelope, store: ObjectStore) -> bytes:
        check_key(env.binding.tenant, env.key)
        if not 0 < env.binding.size <= self.max_bytes:
            raise ValueError("Invalid manifest size")
        return store.read(env.key, env.binding.size + 16, env.cipher_digest)

    def open(self, env: Envelope) -> bytes:
        return self.verify(
            env, self.ciphertext(env, self.store_for(env.binding.tenant))
        )

    def rewrap(self, env: Envelope) -> Envelope:
        ctx = sha(env.binding.aad(env.key))
        tenant = env.binding.tenant
        dek = self.kms.unwrap(tenant, ctx, env.capsule)
        updated = replace(env, capsule=self.kms.wrap(tenant, ctx, dek))
        if self.kms.unwrap(tenant, ctx, updated.capsule) != dek:
            raise ValueError("Rewrap verification failed")
        return updated

    def backup(self, env: Envelope, destination: ObjectStore) -> None:
        blob = self.ciphertext(env, self.store_for(env.binding.tenant))
        self.verify(env, blob)
        destination.put(env.key, blob)
        self.verify(env, self.ciphertext(env, destination))

    def restore(self, env: Envelope, backup: ObjectStore) -> None:
        """Caller supplies an authorized, current catalog snapshot and an isolated restore target."""
        blob = self.ciphertext(env, backup)
        self.verify(env, blob)
        self.store_for(env.binding.tenant).put(env.key, blob)
        self.open(env)

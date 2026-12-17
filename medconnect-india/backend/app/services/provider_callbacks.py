"""Provider callback signature, timestamp freshness, schema, and replay verification."""

from __future__ import annotations

import hashlib
import hmac
import re
import time
from typing import Literal
from pydantic import BaseModel, Field

_PROVIDER_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{6,96}$")
_SIGNATURE_RE = re.compile(r"^[0-9a-f]{64}$")


class ProviderCallbackPayload(BaseModel):
    provider_id: str = Field(min_length=6, max_length=96)
    status: Literal["PROVIDER_ACCEPTED", "DELIVERED", "FAILED", "PERMANENT_FAILURE"]
    epoch: int = Field(ge=1)
    nonce: str = Field(min_length=12, max_length=64)
    signature: str = Field(min_length=64, max_length=64)


class CallbackReplayGuard:
    """Bounded in-memory replay protection for verified provider callbacks."""

    def __init__(self, max_entries: int = 4096) -> None:
        self._seen: dict[str, int] = {}
        self._max_entries = max_entries

    def check_and_record(
        self,
        payload: ProviderCallbackPayload,
        secret: bytes,
        *,
        now_epoch: int | None = None,
        max_age_seconds: int = 120,
    ) -> tuple[bool, str]:
        if not secret or len(secret) < 32:
            return False, "CALLBACK_SECRET_UNCONFIGURED"
        if not _PROVIDER_ID_RE.match(payload.provider_id):
            return False, "INVALID_PROVIDER_ID"
        if not _SIGNATURE_RE.match(payload.signature.lower()):
            return False, "INVALID_SIGNATURE_FORMAT"

        current = int(time.time()) if now_epoch is None else int(now_epoch)
        if abs(current - payload.epoch) > max_age_seconds:
            return False, "CALLBACK_EXPIRED"

        canonical = f"{payload.epoch}.{payload.nonce}.{payload.provider_id}.{payload.status}".encode("utf-8")
        expected = hmac.new(secret, canonical, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, payload.signature.lower()):
            return False, "SIGNATURE_MISMATCH"

        # Prune expired nonces before replay check
        cutoff = current - max_age_seconds
        expired_keys = [k for k, ts in self._seen.items() if ts < cutoff]
        for k in expired_keys:
            self._seen.pop(k, None)

        replay_key = f"{payload.provider_id}:{payload.nonce}"
        if replay_key in self._seen:
            return False, "REPLAY_DETECTED"

        if len(self._seen) >= self._max_entries:
            oldest = next(iter(self._seen))
            self._seen.pop(oldest, None)
        self._seen[replay_key] = payload.epoch
        return True, "VERIFIED"


async def verify_and_record_durable_callback(
    db,
    payload: ProviderCallbackPayload,
    secret: bytes,
    *,
    now_epoch: int | None = None,
    max_age_seconds: int = 120,
) -> tuple[bool, str]:
    """Database-backed durable replay protection across worker restarts and multiple processes."""
    from sqlalchemy import text

    if not secret or len(secret) < 32:
        return False, "CALLBACK_SECRET_UNCONFIGURED"
    if not _PROVIDER_ID_RE.match(payload.provider_id):
        return False, "INVALID_PROVIDER_ID"
    if not _SIGNATURE_RE.match(payload.signature.lower()):
        return False, "INVALID_SIGNATURE_FORMAT"

    current = int(time.time()) if now_epoch is None else int(now_epoch)
    if abs(current - payload.epoch) > max_age_seconds:
        return False, "CALLBACK_EXPIRED"

    canonical = f"{payload.epoch}.{payload.nonce}.{payload.provider_id}.{payload.status}".encode("utf-8")
    expected = hmac.new(secret, canonical, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, payload.signature.lower()):
        return False, "SIGNATURE_MISMATCH"

    payload_sha = hashlib.sha256(canonical).hexdigest()
    inserted = await db.scalar(
        text(
            """
            INSERT INTO provider_callback_nonces (provider_id, nonce, epoch, status, payload_sha256)
            VALUES (:pid, :nonce, :ep, :st, :sha)
            ON CONFLICT (provider_id, nonce) DO NOTHING
            RETURNING nonce
            """
        ),
        {
            "pid": payload.provider_id,
            "nonce": payload.nonce,
            "ep": payload.epoch,
            "st": payload.status,
            "sha": payload_sha,
        },
    )
    if not inserted:
        existing_sha = await db.scalar(
            text(
                """
                SELECT payload_sha256
                FROM provider_callback_nonces
                WHERE provider_id = :pid AND nonce = :nonce
                """
            ),
            {"pid": payload.provider_id, "nonce": payload.nonce},
        )
        if existing_sha and str(existing_sha).strip() != payload_sha:
            return False, "REPLAY_PAYLOAD_CONFLICT"
        return False, "REPLAY_DETECTED"
    return True, "VERIFIED"

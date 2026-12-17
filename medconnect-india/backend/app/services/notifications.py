"""Privacy-preserving delivery port for the isolated notification queue."""
import hashlib
import hmac
import os
import re
import time
from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

import psycopg


@dataclass(frozen=True)
class Receipt:
    state: Literal["FAILED","INVALID_DEVICE","PERMANENT_FAILURE","PROVIDER_ACCEPTED"]
    provider_id: str | None = None


_RECEIPT_ID = re.compile(r"[A-Za-z0-9._/-]{1,160}")


def _valid_receipt(result: object) -> bool:
    if not isinstance(result, Receipt):
        return False
    if result.state == "PROVIDER_ACCEPTED":
        return (isinstance(result.provider_id, str)
                and _RECEIPT_ID.fullmatch(result.provider_id) is not None)
    return (result.state in ("FAILED", "INVALID_DEVICE", "PERMANENT_FAILURE")
            and result.provider_id is None)


class Transport(Protocol):
    def submit(self, *, channel: str, target: UUID, payload: dict[str,str], idempotency: UUID) -> Receipt: ...


class FcmHttpTransport:
    """Server-side FCM HTTP v1 transport interface (requires approved service account outside testing)."""

    def __init__(self, *, project_id: str, endpoint_url: str | None = None) -> None:
        self.project_id = project_id
        self.endpoint_url = endpoint_url or f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"

    def submit(self, *, channel: str, target: UUID, payload: dict[str, str], idempotency: UUID) -> Receipt:
        if os.environ.get("ENVIRONMENT") != "testing":
            raise RuntimeError("Live FCM transport requires approved production Firebase credentials")
        if channel != "FCM":
            return Receipt("PERMANENT_FAILURE")
        if not payload.get("ref") or not payload.get("message"):
            return Receipt("FAILED")
        # Isolated synthetic FCM acceptance (no external network call, no PHI)
        return Receipt("PROVIDER_ACCEPTED", provider_id=f"fcm-syn-{idempotency.hex[:16]}")


def payload(ref: UUID, language: str) -> dict[str,str]:
    return {"ref":str(ref), "message": (
        "आपके खाते में एक नया अपडेट है। AAROGEN में साइन इन करें।" if language=="hi"
        else "You have an account update. Sign in to AAROGEN.")}


def run_once(connection: psycopg.Connection, transport: Transport) -> bool:
    """One lease, one submission. Reuse job UUID on ambiguous retry."""
    if os.environ.get("ENVIRONMENT")!="testing":
        raise RuntimeError("Unapproved delivery environment")
    with connection.transaction():
        job=connection.execute("SELECT mobile_notice.take()").fetchone()[0]
    if not job:
        return False
    try:
        result=transport.submit(channel=job["channel"],target=UUID(job["target"]),
             payload=payload(UUID(job["ref"]),job["language"]),idempotency=UUID(job["job"]))
        if not _valid_receipt(result):
            result = Receipt("FAILED")
    except (OSError, ValueError, TimeoutError):
        result=Receipt("FAILED")
    with connection.transaction():
        return connection.execute("SELECT mobile_notice.finish(%s,%s,%s)",
            (job["lease"],result.state,result.provider_id)).fetchone()[0]


def poll(connection: psycopg.Connection, transport: Transport, stop):
    """An operator must supply an isolated transport and stop signal."""
    while not stop.is_set():
        if not run_once(connection,transport):
            stop.wait(2)


def confirm_test_receipt(connection, provider_id: str, epoch: int, signature: str, secret: bytes) -> bool:
    """Synthetic, authenticated callback contract. No public route or vendor trust."""
    if (os.environ.get("ENVIRONMENT") != "testing" or type(epoch) is not int
            or not 0 <= epoch <= 9999999999 or abs(time.time()-epoch) > 120
            or not isinstance(secret, bytes) or len(secret) < 32
            or not isinstance(provider_id, str) or not _RECEIPT_ID.fullmatch(provider_id)
            or not isinstance(signature, str) or not re.fullmatch(r"[a-f0-9]{64}", signature)):
        return False
    expected=hmac.new(secret,f"{epoch}.{provider_id}.DELIVERED".encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,signature):
        return False
    with connection.transaction():
        return connection.execute("SELECT mobile_notice.confirm_receipt(%s)",(provider_id,)).fetchone()[0]

"""Privacy-preserving delivery port and real FCM HTTP v1 transport for the isolated notification queue."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import os
import re
import time
from typing import Any, Literal, Protocol
from uuid import UUID

import httpx
import jwt
import psycopg

from app.core.logging import logger
from app.services.provider_contracts import (
    DeliveryStatus,
    ProviderMode,
    ProviderOperationResult,
    RetryClass,
    provider_metrics,
)


@dataclass(frozen=True)
class Receipt:
    state: Literal["FAILED", "INVALID_DEVICE", "PERMANENT_FAILURE", "PROVIDER_ACCEPTED"]
    provider_id: str | None = None


_RECEIPT_ID = re.compile(r"[A-Za-z0-9._/-]{1,160}")


def _valid_receipt(result: object) -> bool:
    if not isinstance(result, Receipt):
        return False
    if result.state == "PROVIDER_ACCEPTED":
        return (
            isinstance(result.provider_id, str)
            and _RECEIPT_ID.fullmatch(result.provider_id) is not None
        )
    return (
        result.state in ("FAILED", "INVALID_DEVICE", "PERMANENT_FAILURE")
        and result.provider_id is None
    )


class Transport(Protocol):
    def submit(
        self, *, channel: str, target: UUID, payload: dict[str, str], idempotency: UUID
    ) -> Receipt: ...


class FcmHttpTransport:
    """Configurable FCM HTTP v1 transport.

    Supports explicit ``SYNTHETIC`` (testing-only) and ``SANDBOX`` / ``LIVE``
    modes using Google OAuth2 Service Account JWT assertions over verified HTTPS.
    Live delivery remains BLOCKED unless authorized service-account credentials
    and a real registration token are supplied.
    """

    is_synthetic_only: bool = True

    def __init__(
        self,
        *,
        project_id: str,
        endpoint_url: str | None = None,
        mode: ProviderMode = ProviderMode.SYNTHETIC,
        service_account: dict[str, Any] | None = None,
        token_url: str = "https://oauth2.googleapis.com/token",  # noqa: S107  # Public OAuth2 endpoint URL, not a secret.
        http_client: httpx.Client | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.project_id = project_id
        self.endpoint_url = (
            endpoint_url
            or f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
        )
        self.mode = mode
        self.is_synthetic_only = mode == ProviderMode.SYNTHETIC
        self._service_account = service_account
        self._token_url = token_url
        self._http_client = http_client
        self._timeout = timeout_seconds
        self._cached_access_token: str | None = None
        self._token_expires_at: float = 0.0

    def _get_access_token(self, client: httpx.Client, *, force_refresh: bool = False) -> str:
        now = time.time()
        if (
            not force_refresh
            and self._cached_access_token
            and now < (self._token_expires_at - 60.0)
        ):
            return self._cached_access_token

        sa = self._service_account
        if not sa or not sa.get("client_email") or not sa.get("private_key"):
            raise ValueError("FCM service-account credentials are not configured")

        iat = int(now)
        assertion = jwt.encode(
            {
                "iss": sa["client_email"],
                "scope": "https://www.googleapis.com/auth/firebase.messaging",
                "aud": self._token_url,
                "iat": iat,
                "exp": iat + 3600,
            },
            sa["private_key"],
            algorithm="RS256",
        )
        resp = client.post(
            self._token_url,
            data={
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "assertion": assertion,
            },
            timeout=self._timeout,
        )
        if resp.status_code != 200:
            raise PermissionError(f"FCM OAuth2 token exchange failed ({resp.status_code})")
        body = resp.json()
        token = body.get("access_token")
        if not isinstance(token, str) or not token:
            raise ValueError("FCM OAuth2 response missing access_token")
        expires_in = int(body.get("expires_in", 3600))
        self._cached_access_token = token
        self._token_expires_at = now + max(60, expires_in)
        return token

    def submit_with_token(
        self,
        *,
        device_token: str | None,
        payload: dict[str, str],
        idempotency: UUID,
    ) -> Receipt:
        """Dispatches a privacy-preserving data-only FCM HTTP v1 notification."""
        started = time.perf_counter()
        if self.mode == ProviderMode.DISABLED:
            res = Receipt("PERMANENT_FAILURE")
            provider_metrics.record(
                "fcm",
                ProviderOperationResult(
                    request_id=str(idempotency),
                    operation_id=str(idempotency),
                    status=DeliveryStatus.FAILED,
                    retry_class=RetryClass.PERMANENT,
                    error_code="PROVIDER_DISABLED",
                    latency_ms=(time.perf_counter() - started) * 1000.0,
                ),
            )
            return res

        if self.mode == ProviderMode.SYNTHETIC:
            if os.environ.get("ENVIRONMENT") != "testing":
                raise RuntimeError(
                    "SYNTHETIC FCM transport is restricted to testing; live FCM delivery is BLOCKED"
                )
            if not payload.get("ref") or not payload.get("message"):
                return Receipt("FAILED")
            pid = f"fcm-syn-{idempotency.hex[:16]}"
            provider_metrics.record(
                "fcm",
                ProviderOperationResult(
                    request_id=str(idempotency),
                    operation_id=str(idempotency),
                    status=DeliveryStatus.PROVIDER_ACCEPTED,
                    provider_ref=pid,
                    latency_ms=(time.perf_counter() - started) * 1000.0,
                    synthetic=True,
                ),
            )
            return Receipt("PROVIDER_ACCEPTED", provider_id=pid)

        if not self.project_id or not self.endpoint_url.startswith("https://"):
            return Receipt("PERMANENT_FAILURE")
        if not device_token or not isinstance(device_token, str):
            return Receipt("INVALID_DEVICE")
        if not payload.get("ref") or not payload.get("message"):
            return Receipt("PERMANENT_FAILURE")

        body_json = {
            "message": {
                "token": device_token,
                "data": {
                    "ref": str(payload["ref"]),
                    "message": str(payload["message"]),
                },
            }
        }

        own_client = self._http_client is None
        client = self._http_client or httpx.Client(
            timeout=self._timeout, follow_redirects=False, trust_env=False, verify=True
        )
        retries = 0
        try:
            for attempt in range(2):
                try:
                    access_token = self._get_access_token(client, force_refresh=(attempt > 0))
                    resp = client.post(
                        self.endpoint_url,
                        headers={
                            "Authorization": f"Bearer {access_token}",
                            "Content-Type": "application/json",
                        },
                        content=json.dumps(body_json, separators=(",", ":")),
                        timeout=self._timeout,
                    )
                except PermissionError:
                    provider_metrics.record(
                        "fcm",
                        ProviderOperationResult(
                            request_id=str(idempotency),
                            operation_id=str(idempotency),
                            status=DeliveryStatus.FAILED,
                            retry_class=RetryClass.AUTH_ERROR,
                            error_code="AUTH_ERROR",
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        ),
                        retries=retries,
                    )
                    return Receipt("FAILED")
                except (httpx.HTTPError, ValueError, OSError, TimeoutError):
                    if attempt == 0:
                        retries += 1
                        continue
                    provider_metrics.record(
                        "fcm",
                        ProviderOperationResult(
                            request_id=str(idempotency),
                            operation_id=str(idempotency),
                            status=DeliveryStatus.FAILED,
                            retry_class=RetryClass.TRANSIENT,
                            error_code="NETWORK_TIMEOUT",
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        ),
                        retries=retries,
                    )
                    return Receipt("FAILED")

                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        raw_name = str(data.get("name", ""))
                        msg_id = raw_name.split("/")[-1] if "/" in raw_name else raw_name
                        if not msg_id or not _RECEIPT_ID.fullmatch(msg_id):
                            raise ValueError("Invalid FCM response name")
                    except (ValueError, TypeError):
                        provider_metrics.record(
                            "fcm",
                            ProviderOperationResult(
                                request_id=str(idempotency),
                                operation_id=str(idempotency),
                                status=DeliveryStatus.FAILED,
                                retry_class=RetryClass.TRANSIENT,
                                error_code="MALFORMED_RESPONSE",
                                latency_ms=(time.perf_counter() - started) * 1000.0,
                            ),
                            retries=retries,
                        )
                        return Receipt("FAILED")
                    provider_metrics.record(
                        "fcm",
                        ProviderOperationResult(
                            request_id=str(idempotency),
                            operation_id=str(idempotency),
                            status=DeliveryStatus.PROVIDER_ACCEPTED,
                            provider_ref=msg_id,
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        ),
                        retries=retries,
                    )
                    logger.info("FCM HTTP v1 message accepted for ref=%s", payload["ref"])
                    return Receipt("PROVIDER_ACCEPTED", provider_id=msg_id)

                if resp.status_code == 401 and attempt == 0:
                    self._cached_access_token = None
                    retries += 1
                    continue

                if resp.status_code in (401, 403):
                    provider_metrics.record(
                        "fcm",
                        ProviderOperationResult(
                            request_id=str(idempotency),
                            operation_id=str(idempotency),
                            status=DeliveryStatus.FAILED,
                            retry_class=RetryClass.AUTH_ERROR,
                            error_code="AUTH_ERROR",
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        ),
                        retries=retries,
                    )
                    return Receipt("FAILED")

                if resp.status_code == 404:
                    provider_metrics.record(
                        "fcm",
                        ProviderOperationResult(
                            request_id=str(idempotency),
                            operation_id=str(idempotency),
                            status=DeliveryStatus.FAILED,
                            retry_class=RetryClass.PERMANENT,
                            error_code="UNREGISTERED_DEVICE",
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        ),
                        retries=retries,
                    )
                    return Receipt("INVALID_DEVICE")

                if resp.status_code == 400:
                    err_text = resp.text.upper()
                    if "UNREGISTERED" in err_text or "REGISTRATION_TOKEN" in err_text:
                        return Receipt("INVALID_DEVICE")
                    return Receipt("PERMANENT_FAILURE")

                if resp.status_code in (429, 500, 502, 503, 504):
                    if attempt == 0:
                        retries += 1
                        continue
                    rc = RetryClass.RATE_LIMITED if resp.status_code == 429 else RetryClass.TRANSIENT
                    provider_metrics.record(
                        "fcm",
                        ProviderOperationResult(
                            request_id=str(idempotency),
                            operation_id=str(idempotency),
                            status=DeliveryStatus.FAILED,
                            retry_class=rc,
                            error_code=f"HTTP_{resp.status_code}",
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        ),
                        retries=retries,
                    )
                    return Receipt("FAILED")

                return Receipt("PERMANENT_FAILURE")
        finally:
            if own_client:
                client.close()
        return Receipt("FAILED")

    def submit(
        self, *, channel: str, target: UUID, payload: dict[str, str], idempotency: UUID
    ) -> Receipt:
        if channel != "FCM":
            return Receipt("PERMANENT_FAILURE")
        return self.submit_with_token(
            device_token=(f"synthetic-device-{target}" if self.mode == ProviderMode.SYNTHETIC else None),
            payload=payload,
            idempotency=idempotency,
        )


def payload(ref: UUID, language: str) -> dict[str, str]:
    return {
        "ref": str(ref),
        "message": (
            "आपके खाते में एक नया अपडेट है। AAROGEN में साइन इन करें।"
            if language == "hi"
            else "You have an account update. Sign in to AAROGEN."
        ),
    }


def revalidate_dispatch_authorization(connection: psycopg.Connection, job: dict[str, Any]) -> bool:
    """Re-verify account and resource authorization immediately before external dispatch."""
    fields = ("lease", "job", "ref", "target", "channel", "language")
    if any(not job.get(name) for name in fields):
        return False
    row = connection.execute(
        "SELECT mobile_notice.dispatch_allowed(%s,%s,%s,%s,%s,%s)",
        tuple(job[name] for name in fields),
    ).fetchone()
    return bool(row and row[0] is True)


def run_once(connection: psycopg.Connection, transport: Transport) -> bool:
    """One lease, one submission. Reuse job UUID on ambiguous retry."""
    if os.environ.get("ENVIRONMENT") != "testing":
        raise RuntimeError("Unapproved delivery environment")
    with connection.transaction():
        job = connection.execute("SELECT mobile_notice.take()").fetchone()[0]
    if not job:
        return False
    if not revalidate_dispatch_authorization(connection, job):
        with connection.transaction():
            return connection.execute(
                "SELECT mobile_notice.finish(%s,%s,%s)",
                (job["lease"], "PERMANENT_FAILURE", None),
            ).fetchone()[0]
    try:
        result = transport.submit(
            channel=job["channel"],
            target=UUID(job["target"]),
            payload=payload(UUID(job["ref"]), job["language"]),
            idempotency=UUID(job["job"]),
        )
        if not _valid_receipt(result):
            result = Receipt("FAILED")
    except (OSError, ValueError, TimeoutError):
        result = Receipt("FAILED")
    with connection.transaction():
        return connection.execute(
            "SELECT mobile_notice.finish(%s,%s,%s)",
            (job["lease"], result.state, result.provider_id),
        ).fetchone()[0]


def poll(connection: psycopg.Connection, transport: Transport, stop):
    """An operator must supply an isolated transport and stop signal."""
    while not stop.is_set():
        if not run_once(connection, transport):
            stop.wait(2)


def confirm_test_receipt(
    connection, provider_id: str, epoch: int, signature: str, secret: bytes
) -> bool:
    """Synthetic, authenticated callback contract. No public route or vendor trust."""
    if (
        os.environ.get("ENVIRONMENT") != "testing"
        or type(epoch) is not int
        or not 0 <= epoch <= 9999999999
        or abs(time.time() - epoch) > 120
        or not isinstance(secret, bytes)
        or len(secret) < 32
        or not isinstance(provider_id, str)
        or not _RECEIPT_ID.fullmatch(provider_id)
        or not isinstance(signature, str)
        or not re.fullmatch(r"[a-f0-9]{64}", signature)
    ):
        return False
    expected = hmac.new(
        secret, f"{epoch}.{provider_id}.DELIVERED".encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return False
    with connection.transaction():
        return connection.execute(
            "SELECT mobile_notice.confirm_receipt(%s)", (provider_id,)
        ).fetchone()[0]

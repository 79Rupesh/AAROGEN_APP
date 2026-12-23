"""MedConnect India — Provider-Independent Secure Mobile OTP Service.

Implements zero-plaintext OTP storage using HMAC-SHA256, 5-minute expiry,
60-second resend cooldown, brute-force protection, and multi-worker database persistence.
"""

import hmac
import hashlib
import re
import secrets
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from enum import Enum
from math import ceil
from typing import Awaitable, Callable, Optional, Dict, List
from collections import defaultdict
from sqlalchemy import select, and_, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.core.crypto import compute_blind_index
from app.services.provider_contracts import (
    DeliveryStatus,
    ProviderOperationResult,
    RetryClass,
    provider_metrics,
)

# In-memory IP rate limiter: tracks OTP request timestamps per IP address
# Max 10 requests per 60-second sliding window per client IP
_ip_request_timestamps: Dict[str, List[float]] = defaultdict(list)
IP_RATE_LIMIT_WINDOW = 60.0  # seconds
IP_MAX_REQUESTS_PER_WINDOW = 10


class OTPFailure(str, Enum):
    INVALID = "OTP_INVALID"
    EXPIRED = "OTP_EXPIRED"
    ATTEMPTS = "OTP_ATTEMPTS"
    COOLDOWN = "OTP_COOLDOWN"
    THROTTLED = "OTP_THROTTLED"
    UNAVAILABLE = "OTP_UNAVAILABLE"
    DELIVERY = "OTP_DELIVERY_UNCONFIRMED"


@dataclass(frozen=True)
class OTPResult:
    message: str
    failure: OTPFailure | None = None
    retry_after: int | None = None


def normalize_indian_mobile(phone: str) -> str:
    """Normalizes Indian and international mobile numbers into E.164 format (+91XXXXXXXXXX).
    
    Raises:
        ValueError: If phone number format is invalid.
    """
    if not phone or not isinstance(phone, str):
        raise ValueError("Mobile number is required.")

    # Strip all non-digit characters except leading '+'
    clean = re.sub(r"[^\d+]", "", phone.strip())
    
    # Handle numbers starting with +91, 91, or 0
    if clean.startswith("+91") and len(clean) == 13 and clean[3:].isdigit():
        standard = clean
    elif clean.startswith("91") and len(clean) == 12 and clean.isdigit():
        standard = f"+{clean}"
    elif clean.startswith("0") and len(clean) == 11 and clean[1:].isdigit():
        standard = f"+91{clean[1:]}"
    elif len(clean) == 10 and clean.isdigit() and clean[0] in "6789":
        standard = f"+91{clean}"
    else:
        # Check standard international 10-15 digits starting with +
        if clean.startswith("+") and 11 <= len(clean) <= 16 and clean[1:].isdigit():
            standard = clean
        else:
            raise ValueError("Invalid mobile phone number format. Enter a valid 10-digit mobile number.")

    return standard


# ----------------- SMS PROVIDER INTERFACE -----------------

class BaseSMSProvider(ABC):
    """Abstract base class for all SMS/WhatsApp message dispatch providers."""

    @abstractmethod
    async def send_otp(self, phone_number: str, otp_code: str, purpose: str) -> bool:
        """Dispatches an OTP to the destination phone number."""
        pass


class MockSMSProvider(BaseSMSProvider):
    """Development & automated test SMS provider with zero plaintext log exposure."""

    def __init__(self):
        self.sent_history: list = []

    async def send_otp(self, phone_number: str, otp_code: str, purpose: str) -> bool:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError(
                "CRITICAL SECURITY ALERT: MockSMSProvider is strictly prohibited in production mode."
            )
        # Record dispatch for test assertions without logging OTP in production
        self.sent_history.append({
            "phone_masked": f"{phone_number[:5]}****{phone_number[-2:]}",
            "purpose": purpose,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "_dev_otp": otp_code  # Only accessible by tests in memory
        })
        logger.info("Synthetic verification dispatch recorded")
        return True


def map_twilio_status(raw_status: str) -> DeliveryStatus:
    s = (raw_status or "").strip().lower()
    if s in {"queued", "accepted", "sending", "scheduled"}:
        return DeliveryStatus.PROVIDER_ACCEPTED
    if s in {"delivered", "read"}:
        return DeliveryStatus.DELIVERED
    if s == "canceled":
        return DeliveryStatus.CANCELLED
    return DeliveryStatus.FAILED


def verify_twilio_webhook_signature(
    url: str,
    params: dict[str, str],
    signature: str,
    auth_token: str,
) -> bool:
    """Verifies Twilio X-Twilio-Signature (HMAC-SHA1 base64 over URL + sorted params)."""
    import base64

    if not url or not signature or not auth_token:
        return False
    canonical = url + "".join(f"{k}{params[k]}" for k in sorted(params.keys()))
    digest = hmac.new(auth_token.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha1).digest()
    expected = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(expected, signature.strip())


class TwilioSMSProvider(BaseSMSProvider):
    """Production Twilio SMS provider using Twilio Programmable Messaging REST API."""

    def __init__(self, *, transport_client=None) -> None:
        self._transport_client = transport_client

    async def send_otp_result(self, phone_number: str, otp_code: str, purpose: str) -> ProviderOperationResult:
        import httpx
        import uuid

        started = time.perf_counter()
        op_id = str(uuid.uuid4())
        if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN or not settings.TWILIO_FROM_NUMBER:
            logger.error("Twilio credentials or sender number not configured; cannot dispatch live SMS.")
            res = ProviderOperationResult(
                request_id=op_id,
                operation_id=op_id,
                status=DeliveryStatus.FAILED,
                retry_class=RetryClass.PERMANENT,
                error_code="SMS_NOT_CONFIGURED",
                latency_ms=(time.perf_counter() - started) * 1000.0,
            )
            provider_metrics.record("sms_otp", res)
            return res

        norm_dest = normalize_indian_mobile(phone_number)
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        body = f"Your AAROGEN verification code is {otp_code}. Valid for {settings.OTP_EXPIRY_SECONDS // 60} minutes. Do not share this code."

        own_client = self._transport_client is None
        client = self._transport_client or httpx.AsyncClient(timeout=10.0, follow_redirects=False, trust_env=False)
        retries = 0
        try:
            for attempt in range(2):
                try:
                    resp = await client.post(
                        url,
                        auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                        data={"To": norm_dest, "From": settings.TWILIO_FROM_NUMBER, "Body": body},
                    )
                except (httpx.HTTPError, ValueError):
                    if attempt == 0:
                        retries += 1
                        continue
                    logger.warning("Twilio SMS acceptance could not be confirmed")
                    res = ProviderOperationResult(
                        request_id=op_id,
                        operation_id=op_id,
                        status=DeliveryStatus.FAILED,
                        retry_class=RetryClass.TRANSIENT,
                        error_code="NETWORK_TIMEOUT",
                        latency_ms=(time.perf_counter() - started) * 1000.0,
                    )
                    provider_metrics.record("sms_otp", res, retries=retries)
                    return res

                if resp.status_code in (200, 201):
                    payload = resp.json()
                    sid = payload.get("sid") if isinstance(payload, dict) else None
                    mapped = map_twilio_status(str(payload.get("status", "queued"))) if isinstance(payload, dict) else DeliveryStatus.FAILED
                    if not sid or mapped == DeliveryStatus.FAILED:
                        res = ProviderOperationResult(
                            request_id=op_id,
                            operation_id=op_id,
                            status=DeliveryStatus.FAILED,
                            retry_class=RetryClass.PERMANENT,
                            error_code="TWILIO_REJECTED",
                            latency_ms=(time.perf_counter() - started) * 1000.0,
                        )
                        provider_metrics.record("sms_otp", res, retries=retries)
                        return res
                    logger.info("Twilio accepted the SMS request")
                    res = ProviderOperationResult(
                        request_id=op_id,
                        operation_id=op_id,
                        status=mapped,
                        provider_ref=str(sid),
                        latency_ms=(time.perf_counter() - started) * 1000.0,
                    )
                    provider_metrics.record("sms_otp", res, retries=retries)
                    return res

                if resp.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                    retries += 1
                    continue

                if resp.status_code in (401, 403):
                    rc, ec = RetryClass.AUTH_ERROR, "AUTH_ERROR"
                elif resp.status_code == 429:
                    rc, ec = RetryClass.RATE_LIMITED, "RATE_LIMITED"
                elif resp.status_code == 400:
                    rc, ec = RetryClass.PERMANENT, "INVALID_RECIPIENT"
                else:
                    rc, ec = RetryClass.TRANSIENT, f"HTTP_{resp.status_code}"
                logger.warning("Twilio SMS request returned status=%d", resp.status_code)
                res = ProviderOperationResult(
                    request_id=op_id,
                    operation_id=op_id,
                    status=DeliveryStatus.FAILED,
                    retry_class=rc,
                    error_code=ec,
                    latency_ms=(time.perf_counter() - started) * 1000.0,
                )
                provider_metrics.record("sms_otp", res, retries=retries)
                return res
        finally:
            if own_client:
                await client.aclose()
        return ProviderOperationResult(
            request_id=op_id,
            operation_id=op_id,
            status=DeliveryStatus.FAILED,
            retry_class=RetryClass.TRANSIENT,
            error_code="SMS_UNKNOWN_FAILURE",
        )

    async def send_otp(self, phone_number: str, otp_code: str, purpose: str) -> bool:
        res = await self.send_otp_result(phone_number, otp_code, purpose)
        return res.status in (DeliveryStatus.PROVIDER_ACCEPTED, DeliveryStatus.DELIVERED)


# Provider instance
_mock_provider = MockSMSProvider()
_twilio_provider = TwilioSMSProvider()


def get_sms_provider() -> BaseSMSProvider:
    """Returns the configured SMS provider instance; rejects unknown providers."""
    provider_name = settings.SMS_PROVIDER.strip().lower()
    if provider_name == "twilio":
        return _twilio_provider
    if provider_name == "mock":
        if settings.ENVIRONMENT.strip().lower() == "production":
            raise RuntimeError("MockSMSProvider is strictly prohibited in production mode.")
        return _mock_provider
    raise ValueError(f"Unsupported SMS_PROVIDER '{settings.SMS_PROVIDER}'. Refusing silent fallback to mock.")


# ----------------- OTP CORE SERVICE -----------------

class OTPService:
    """Enterprise OTP verification and rate-limiting service."""

    @staticmethod
    def compute_verifier_hash(phone_number: str, otp: str, purpose: str) -> str:
        """Computes HMAC-SHA256 verifier hash using server-side secret pepper."""
        message = f"{phone_number}:{otp}:{purpose}".encode("utf-8")
        pepper = settings.OTP_PEPPER.encode("utf-8")
        return hmac.new(pepper, message, hashlib.sha256).hexdigest()

    @staticmethod
    async def dispatch(phone: str, code: str, purpose: str) -> bool:
        try:
            accepted = await get_sms_provider().send_otp(phone, code, purpose)
        except Exception:
            accepted = False
        if not accepted:
            logger.warning("OTP provider acceptance unconfirmed")
        return accepted

    @classmethod
    async def request_otp(
        cls,
        phone_number: str,
        purpose: str,
        session: AsyncSession,
        client_ip: Optional[str] = None,
        *,
        deliver: bool = True,
        defer: Callable[[Callable[[str, str, str], Awaitable[bool]], str, str, str], None] | None = None,
    ) -> OTPResult:
        """Persist the challenge and cooldown before asking the configured provider."""
        from app.models.patient import OTPVerification

        # 0. Distributed cross-worker IP rate limiting to prevent SMS flooding and toll fraud
        effective_max = IP_MAX_REQUESTS_PER_WINDOW
        if settings.ENVIRONMENT in {"development", "testing"} and client_ip in {"127.0.0.1", "::1", "localhost", "testclient"}:
            effective_max = 500

        if client_ip and client_ip not in {"unknown"}:
            now_dt = datetime.now(timezone.utc)
            cutoff_dt = now_dt - timedelta(seconds=IP_RATE_LIMIT_WINDOW)
            try:
                rate_stmt = text("""
                    INSERT INTO ip_rate_limits (ip_address, request_count, window_start, updated_at)
                    VALUES (:ip, 1, :now, :now)
                    ON CONFLICT (ip_address) DO UPDATE
                    SET request_count = CASE 
                            WHEN ip_rate_limits.window_start < :cutoff THEN 1
                            ELSE ip_rate_limits.request_count + 1
                        END,
                        window_start = CASE
                            WHEN ip_rate_limits.window_start < :cutoff THEN :now
                            ELSE ip_rate_limits.window_start
                        END,
                        updated_at = :now
                    RETURNING request_count;
                """)
                rate_res = await session.execute(rate_stmt, {"ip": client_ip, "now": now_dt, "cutoff": cutoff_dt})
                row = rate_res.fetchone()
                await session.commit()
                if row and row[0] > effective_max:
                    return OTPResult("Too many OTP requests. Please wait before retrying.",
                                     OTPFailure.THROTTLED, int(IP_RATE_LIMIT_WINDOW))
            except Exception:
                await session.rollback()
                logger.error("Distributed OTP rate limiter unavailable")
                # In production, fail closed to prevent toll fraud and SMS bombing during database degradation
                if settings.ENVIRONMENT.lower() in {"production", "staging"}:
                    return OTPResult("Rate limiter service unavailable. Please retry shortly.", OTPFailure.UNAVAILABLE)

                # Fallback to local memory limiter if table inaccessible in non-production
                now_ts = time.time()
                ts_cutoff = now_ts - IP_RATE_LIMIT_WINDOW
                _ip_request_timestamps[client_ip] = [ts for ts in _ip_request_timestamps[client_ip] if ts > ts_cutoff]
                if len(_ip_request_timestamps[client_ip]) >= effective_max:
                    return OTPResult("Too many OTP requests. Please wait before retrying.",
                                     OTPFailure.THROTTLED, int(IP_RATE_LIMIT_WINDOW))
                _ip_request_timestamps[client_ip].append(now_ts)

        norm_phone = normalize_indian_mobile(phone_number)
        blind_idx = compute_blind_index(norm_phone)
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"otp:{purpose}:{blind_idx}"},
        )
        now = datetime.now(timezone.utc)

        # 1. Check existing unexpired OTP for resend cooldown
        stmt = (
            select(OTPVerification)
            .where(
                and_(
                    OTPVerification.phone_blind_index == blind_idx,
                    OTPVerification.purpose == purpose,
                    OTPVerification.is_verified == False,
                    OTPVerification.expires_at > now
                )
            )
            .order_by(OTPVerification.created_at.desc())
            .limit(1)
            .with_for_update()
        )
        res = await session.execute(stmt)
        active_otp = res.scalars().first()

        if active_otp and active_otp.resend_after > now:
            remaining_seconds = ceil((active_otp.resend_after - now).total_seconds())
            return OTPResult(f"Please wait {remaining_seconds} seconds before requesting a new OTP.",
                             OTPFailure.COOLDOWN, remaining_seconds)

        # 2. Invalidate previous unverified OTPs for this phone and purpose
        if active_otp:
            active_otp.is_verified = False
            active_otp.expires_at = now  # Expire immediately

        # 3. Generate 6-digit cryptographic OTP
        otp_digits = f"{secrets.randbelow(900000) + 100000}"
        verifier_hash = cls.compute_verifier_hash(
            norm_phone, otp_digits if deliver else secrets.token_urlsafe(32), purpose,
        )

        expires_at = now + timedelta(seconds=settings.OTP_EXPIRY_SECONDS)
        resend_after = now + timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS)

        new_record = OTPVerification(
            phone_blind_index=blind_idx,
            otp_verifier_hash=verifier_hash,
            purpose=purpose,
            attempts=0,
            max_attempts=settings.OTP_MAX_ATTEMPTS,
            expires_at=expires_at,
            resend_after=resend_after,
            is_verified=False
        )
        session.add(new_record)
        await session.commit()
        if deliver:
            if defer is not None:
                defer(cls.dispatch, norm_phone, otp_digits, purpose)
            elif not await cls.dispatch(norm_phone, otp_digits, purpose):
                return OTPResult("SMS provider acceptance could not be confirmed.", OTPFailure.DELIVERY,
                                 settings.OTP_RESEND_COOLDOWN_SECONDS)
        return OTPResult("Verification request accepted.", retry_after=settings.OTP_RESEND_COOLDOWN_SECONDS)

    @classmethod
    async def verify_otp(
        cls,
        phone_number: str,
        otp_input: str,
        purpose: str,
        session: AsyncSession
    ) -> OTPResult:
        """Atomically verifies the submitted OTP against the HMAC verifier hash.

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        from app.models.patient import OTPVerification

        norm_phone = normalize_indian_mobile(phone_number)
        blind_idx = compute_blind_index(norm_phone)
        now = datetime.now(timezone.utc)

        # 1. Fetch active, non-expired OTP record
        stmt = (
            select(OTPVerification)
            .where(
                and_(
                    OTPVerification.phone_blind_index == blind_idx,
                    OTPVerification.purpose == purpose,
                    OTPVerification.is_verified == False
                )
            )
            .order_by(OTPVerification.created_at.desc())
            .limit(1).with_for_update()
        )
        res = await session.execute(stmt)
        record = res.scalars().first()

        if not record:
            return OTPResult("Invalid or expired verification code.", OTPFailure.INVALID)

        if record.expires_at < now:
            return OTPResult("Verification code has expired. Please request a new one.", OTPFailure.EXPIRED)

        if record.attempts >= record.max_attempts:
            return OTPResult("Maximum verification attempts exceeded. Please request a new code.", OTPFailure.ATTEMPTS)

        # Increment attempt counter atomically
        record.attempts += 1

        # 2. Check candidate hash against stored HMAC verifier
        candidate_hash = cls.compute_verifier_hash(norm_phone, otp_input.strip(), purpose)
        if not secrets.compare_digest(candidate_hash, record.otp_verifier_hash):
            remaining = record.max_attempts - record.attempts
            await session.commit()
            if remaining <= 0:
                return OTPResult("Too many incorrect attempts. This code is now invalid.", OTPFailure.ATTEMPTS)
            return OTPResult(f"Incorrect verification code. {remaining} attempts remaining.", OTPFailure.INVALID)

        # 3. Successful match - mark verified and expire immediately to prevent replay
        record.is_verified = True
        record.verified_at = now
        record.expires_at = now
        await session.commit()

        return OTPResult("Mobile number verified successfully.")

    @classmethod
    async def cleanup_expired_rate_limits(cls, session: AsyncSession, retention_minutes: int = 60) -> int:
        """Purges rate limit records older than retention period to control database table growth."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=retention_minutes)
        stmt = text("DELETE FROM ip_rate_limits WHERE updated_at < :cutoff;")
        res = await session.execute(stmt, {"cutoff": cutoff})
        await session.commit()
        return res.rowcount or 0

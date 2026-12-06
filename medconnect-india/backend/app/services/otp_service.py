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
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple, Dict, List
from collections import defaultdict
from sqlalchemy import select, and_, update, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.core.crypto import compute_blind_index

# In-memory IP rate limiter: tracks OTP request timestamps per IP address
# Max 10 requests per 60-second sliding window per client IP
_ip_request_timestamps: Dict[str, List[float]] = defaultdict(list)
IP_RATE_LIMIT_WINDOW = 60.0  # seconds
IP_MAX_REQUESTS_PER_WINDOW = 10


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
        logger.info(
            "MockSMSProvider dispatched OTP for purpose=%s to %s****%s",
            purpose,
            phone_number[:5],
            phone_number[-2:]
        )
        return True


class TwilioSMSProvider(BaseSMSProvider):
    """Production Twilio SMS provider using Twilio Programmable Messaging REST API."""

    async def send_otp(self, phone_number: str, otp_code: str, purpose: str) -> bool:
        if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN or not settings.TWILIO_FROM_NUMBER:
            logger.error("Twilio credentials or sender number not configured; cannot dispatch live SMS.")
            return False

        import asyncio
        import httpx
        norm_dest = normalize_indian_mobile(phone_number)
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        body = f"Your MedConnect India verification code for {purpose} is {otp_code}. Valid for {settings.OTP_EXPIRY_SECONDS // 60} minutes. Do not share this code."

        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        url,
                        auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                        data={
                            "To": norm_dest,
                            "From": settings.TWILIO_FROM_NUMBER,
                            "Body": body,
                        },
                    )
                if resp.status_code in (200, 201):
                    data = resp.json()
                    if not data.get("sid"):
                        logger.error("Twilio API response missing message SID")
                        return False
                    logger.info("Twilio SMS dispatched successfully (sid_prefix=%s)", str(data["sid"])[:6])
                    return True
                if resp.status_code >= 500 and attempt == 0:
                    await asyncio.sleep(0.5)
                    continue
                logger.error("Twilio API returned non-success status=%d", resp.status_code)
                return False
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                if attempt == 0:
                    await asyncio.sleep(0.5)
                    continue
                logger.error("Twilio SMS dispatch failed after retry: %s", type(exc).__name__)
                return False
            except Exception as exc:
                logger.error("Twilio SMS dispatch failed: %s", type(exc).__name__)
                return False
        return False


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

    @classmethod
    async def request_otp(
        cls,
        phone_number: str,
        purpose: str,
        session: AsyncSession,
        client_ip: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Issues a new 6-digit cryptographic OTP, enforces cooldown, and dispatches via provider.

        Returns:
            Tuple[bool, str]: (Success, User-friendly message)
        """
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
                if row and row[0] > effective_max:
                    logger.warning("Distributed rate limit exceeded for client IP: %s (count=%d)", client_ip, row[0])
                    return False, "Too many OTP requests from this network. Please wait a minute before retrying."
            except Exception as ex:
                logger.error("Distributed database rate limit error: %s", ex)
                # In production, fail closed to prevent toll fraud and SMS bombing during database degradation
                if settings.ENVIRONMENT.lower() == "production":
                    logger.critical("Failing closed on database rate limit failure in production.")
                    return False, "Rate limiter service unavailable. Please retry in a few moments."

                # Fallback to local memory limiter if table inaccessible in non-production
                now_ts = time.time()
                ts_cutoff = now_ts - IP_RATE_LIMIT_WINDOW
                _ip_request_timestamps[client_ip] = [ts for ts in _ip_request_timestamps[client_ip] if ts > ts_cutoff]
                if len(_ip_request_timestamps[client_ip]) >= effective_max:
                    return False, "Too many OTP requests from this network. Please wait a minute before retrying."
                _ip_request_timestamps[client_ip].append(now_ts)

        norm_phone = normalize_indian_mobile(phone_number)
        blind_idx = compute_blind_index(norm_phone)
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
        )
        res = await session.execute(stmt)
        active_otp = res.scalars().first()

        if active_otp and active_otp.resend_after > now:
            remaining_seconds = int((active_otp.resend_after - now).total_seconds())
            return False, f"Please wait {remaining_seconds} seconds before requesting a new OTP."

        # 2. Invalidate previous unverified OTPs for this phone and purpose
        if active_otp:
            active_otp.is_verified = False
            active_otp.expires_at = now  # Expire immediately

        # 3. Generate 6-digit cryptographic OTP
        otp_digits = f"{secrets.randbelow(900000) + 100000}"
        verifier_hash = cls.compute_verifier_hash(norm_phone, otp_digits, purpose)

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
        await session.flush()

        # 4. Dispatch via SMS provider and verify delivery confirmation before committing cooldown
        provider = get_sms_provider()
        dispatched = await provider.send_otp(norm_phone, otp_digits, purpose)
        if not dispatched:
            await session.rollback()
            logger.error("SMS dispatch failed for provider=%s to destination", settings.SMS_PROVIDER)
            return False, "Failed to deliver SMS verification code. Please verify your phone number and try again."

        await session.commit()
        return True, "Verification code sent successfully."

    @classmethod
    async def verify_otp(
        cls,
        phone_number: str,
        otp_input: str,
        purpose: str,
        session: AsyncSession
    ) -> Tuple[bool, str]:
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
            return False, "Invalid or expired verification code."

        if record.expires_at < now:
            return False, "Verification code has expired. Please request a new one."

        if record.attempts >= record.max_attempts:
            return False, "Maximum verification attempts exceeded. Please request a new code."

        # Increment attempt counter atomically
        record.attempts += 1

        # 2. Check candidate hash against stored HMAC verifier
        candidate_hash = cls.compute_verifier_hash(norm_phone, otp_input.strip(), purpose)
        if not secrets.compare_digest(candidate_hash, record.otp_verifier_hash):
            remaining = record.max_attempts - record.attempts
            await session.commit()
            if remaining <= 0:
                return False, "Too many incorrect attempts. This code is now invalid."
            return False, f"Incorrect verification code. {remaining} attempts remaining."

        # 3. Successful match - mark verified and expire immediately to prevent replay
        record.is_verified = True
        record.verified_at = now
        record.expires_at = now
        await session.commit()

        return True, "Mobile number verified successfully."

    @classmethod
    async def cleanup_expired_rate_limits(cls, session: AsyncSession, retention_minutes: int = 60) -> int:
        """Purges rate limit records older than retention period to control database table growth."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=retention_minutes)
        stmt = text("DELETE FROM ip_rate_limits WHERE updated_at < :cutoff;")
        res = await session.execute(stmt, {"cutoff": cutoff})
        await session.commit()
        return res.rowcount or 0

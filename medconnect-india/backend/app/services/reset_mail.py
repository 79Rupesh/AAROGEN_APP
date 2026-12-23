"""Hardened SMTP (SMTPS / STARTTLS) and synthetic email delivery adapters with header-injection protection."""

from __future__ import annotations

from dataclasses import dataclass
from email.message import EmailMessage
import re
import smtplib
import ssl
import time
import uuid

from app.core.config import settings
from app.core.logging import logger
from app.services.provider_contracts import (
    DeliveryStatus,
    ProviderOperationResult,
    RetryClass,
    provider_metrics,
)

_EMAIL_SAFE_RE = re.compile(r"^[^@\s\r\n\x00]+@[^@\s\r\n\x00]+\.[^@\s\r\n\x00]+$")


@dataclass(frozen=True)
class EmailDispatchResult:
    accepted: bool
    mode: str
    error_code: str | None = None


def validate_email_recipient(recipient: str) -> str:
    """Rejects CR/LF/NUL control characters to prevent SMTP header injection."""
    if not isinstance(recipient, str):
        raise ValueError("Invalid email recipient")
    cleaned = recipient.strip()
    if any(ch in cleaned for ch in ("\r", "\n", "\x00")) or not _EMAIL_SAFE_RE.match(cleaned):
        raise ValueError("Invalid email recipient format")
    return cleaned


def _reject_header_injection(value: str, label: str) -> str:
    if not isinstance(value, str) or any(ch in value for ch in ("\r", "\n", "\x00")):
        raise ValueError(f"Invalid {label}")
    return value.strip()


def send_reset_code_result(recipient: str, code: str) -> ProviderOperationResult:
    """Dispatches password reset verification via configured email adapter with normalized result."""
    started = time.perf_counter()
    op_id = str(uuid.uuid4())
    safe_recipient = validate_email_recipient(recipient)
    safe_code = _reject_header_injection(str(code), "verification code")
    if not safe_code:
        raise ValueError("Invalid verification code")

    mode = getattr(settings, "EMAIL_PROVIDER", "mock")
    if mode == "mock" and not settings.SMTP_HOST:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("Mock email provider is strictly prohibited in production")
        logger.info("Synthetic email dispatch recorded (mode=mock)")
        res = ProviderOperationResult(
            request_id=op_id,
            operation_id=op_id,
            status=DeliveryStatus.PROVIDER_ACCEPTED,
            provider_ref=f"smtp-syn-{op_id[:12]}",
            latency_ms=(time.perf_counter() - started) * 1000.0,
            synthetic=True,
        )
        provider_metrics.record("smtp", res)
        return res

    if not settings.SMTP_HOST or not settings.SMTP_FROM:
        logger.error("SMTP configuration incomplete; email dispatch aborted")
        res = ProviderOperationResult(
            request_id=op_id,
            operation_id=op_id,
            status=DeliveryStatus.FAILED,
            retry_class=RetryClass.PERMANENT,
            error_code="SMTP_NOT_CONFIGURED",
            latency_ms=(time.perf_counter() - started) * 1000.0,
        )
        provider_metrics.record("smtp", res)
        return res

    safe_from = _reject_header_injection(settings.SMTP_FROM, "SMTP sender")
    message = EmailMessage()
    message["Subject"] = "Reset your AAROGEN password"
    message["From"] = safe_from
    message["To"] = safe_recipient
    message.set_content(
        "Enter this code on the AAROGEN password reset page within one hour.\n\n"
        f"{safe_code}\n"
    )

    use_starttls = bool(getattr(settings, "SMTP_USE_STARTTLS", False)) or int(settings.SMTP_PORT) == 587
    tls_ctx = ssl.create_default_context()
    retries = 0
    for attempt in range(2):
        try:
            if use_starttls:
                with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as mail:
                    mail.ehlo()
                    mail.starttls(context=tls_ctx)
                    mail.ehlo()
                    if settings.SMTP_USERNAME:
                        mail.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                    mail.send_message(message)
            else:
                with smtplib.SMTP_SSL(
                    settings.SMTP_HOST,
                    settings.SMTP_PORT,
                    timeout=10,
                    context=tls_ctx,
                ) as mail:
                    if settings.SMTP_USERNAME:
                        mail.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                    mail.send_message(message)
            logger.info("SMTP email accepted by configured relay")
            res = ProviderOperationResult(
                request_id=op_id,
                operation_id=op_id,
                status=DeliveryStatus.PROVIDER_ACCEPTED,
                provider_ref=f"smtp-accepted-{op_id[:12]}",
                latency_ms=(time.perf_counter() - started) * 1000.0,
            )
            provider_metrics.record("smtp", res, retries=retries)
            return res
        except (smtplib.SMTPAuthenticationError, smtplib.SMTPRecipientsRefused) as exc:
            err_code = "AUTH_ERROR" if isinstance(exc, smtplib.SMTPAuthenticationError) else "INVALID_RECIPIENT"
            rc = RetryClass.AUTH_ERROR if isinstance(exc, smtplib.SMTPAuthenticationError) else RetryClass.PERMANENT
            res = ProviderOperationResult(
                request_id=op_id,
                operation_id=op_id,
                status=DeliveryStatus.FAILED,
                retry_class=rc,
                error_code=err_code,
                latency_ms=(time.perf_counter() - started) * 1000.0,
            )
            provider_metrics.record("smtp", res, retries=retries)
            return res
        except (OSError, smtplib.SMTPException):
            if attempt == 0:
                retries += 1
                continue
            logger.error("Password reset email delivery failed")
            res = ProviderOperationResult(
                request_id=op_id,
                operation_id=op_id,
                status=DeliveryStatus.FAILED,
                retry_class=RetryClass.TRANSIENT,
                error_code="SMTP_DELIVERY_FAILED",
                latency_ms=(time.perf_counter() - started) * 1000.0,
            )
            provider_metrics.record("smtp", res, retries=retries)
            return res
    return ProviderOperationResult(
        request_id=op_id,
        operation_id=op_id,
        status=DeliveryStatus.FAILED,
        retry_class=RetryClass.TRANSIENT,
        error_code="SMTP_DELIVERY_FAILED",
    )


def send_reset_code_checked(recipient: str, code: str) -> EmailDispatchResult:
    """Backward-compatible wrapper returning EmailDispatchResult."""
    res = send_reset_code_result(recipient, code)
    return EmailDispatchResult(
        accepted=res.status in (DeliveryStatus.PROVIDER_ACCEPTED, DeliveryStatus.DELIVERED),
        mode="mock" if res.synthetic else "smtp",
        error_code=res.error_code,
    )


def send_reset_code(recipient: str, code: str) -> None:
    """Backward-compatible wrapper preserving existing auth reset_outbox test contract."""
    send_reset_code_checked(recipient, code)

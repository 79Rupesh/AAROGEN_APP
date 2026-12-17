"""Hardened SMTP and synthetic email delivery adapters with header-injection protection."""

from __future__ import annotations

from dataclasses import dataclass
from email.message import EmailMessage
import re
import smtplib
import ssl

from app.core.config import settings
from app.core.logging import logger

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


def send_reset_code_checked(recipient: str, code: str) -> EmailDispatchResult:
    """Dispatches password reset verification via configured email adapter with redacted logging."""
    safe_recipient = validate_email_recipient(recipient)
    if any(ch in str(code) for ch in ("\r", "\n", "\x00")) or not str(code).strip():
        raise ValueError("Invalid verification code")

    mode = getattr(settings, "EMAIL_PROVIDER", "mock")
    if mode == "mock" and not settings.SMTP_HOST:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("Mock email provider is strictly prohibited in production")
        logger.info("Synthetic email dispatch recorded (mode=mock)")
        return EmailDispatchResult(accepted=True, mode="mock")

    if not settings.SMTP_HOST or not settings.SMTP_FROM:
        logger.error("SMTP configuration incomplete; email dispatch aborted")
        return EmailDispatchResult(accepted=False, mode="smtp", error_code="SMTP_NOT_CONFIGURED")

    message = EmailMessage()
    message["Subject"] = "Reset your AAROGEN password"
    message["From"] = settings.SMTP_FROM
    message["To"] = safe_recipient
    message.set_content(
        "Enter this code on the AAROGEN password reset page within one hour.\n\n"
        f"{code}\n"
    )
    try:
        with smtplib.SMTP_SSL(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=10,
            context=ssl.create_default_context(),
        ) as mail:
            if settings.SMTP_USERNAME:
                mail.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            mail.send_message(message)
        logger.info("SMTP email accepted by configured relay")
        return EmailDispatchResult(accepted=True, mode="smtp")
    except (OSError, smtplib.SMTPException):
        logger.error("Password reset email delivery failed")
        return EmailDispatchResult(accepted=False, mode="smtp", error_code="SMTP_DELIVERY_FAILED")


def send_reset_code(recipient: str, code: str) -> None:
    """Backward-compatible wrapper preserving existing auth reset_outbox test contract."""
    send_reset_code_checked(recipient, code)

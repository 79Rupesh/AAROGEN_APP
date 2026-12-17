"""Redacted operational status summary for external provider adapters (zero secrets)."""

from __future__ import annotations

from dataclasses import dataclass
from app.core.config import settings


@dataclass(frozen=True)
class ProviderStatusEntry:
    category: str
    mode: str
    configured: bool
    live_enabled: bool


def get_provider_status_summary() -> list[ProviderStatusEntry]:
    """Returns sanitized provider availability without exposing credentials or PII."""
    sms_mode = settings.SMS_PROVIDER
    sms_live = (
        sms_mode == "twilio"
        and bool(settings.TWILIO_ACCOUNT_SID)
        and bool(settings.TWILIO_AUTH_TOKEN)
        and bool(settings.TWILIO_FROM_NUMBER)
    )

    email_mode = getattr(settings, "EMAIL_PROVIDER", "mock")
    email_live = email_mode == "smtp" and bool(settings.SMTP_HOST) and bool(settings.SMTP_FROM)

    fcm_mode = getattr(settings, "FCM_PROVIDER", "disabled")
    fcm_live = fcm_mode == "fcm_v1" and bool(getattr(settings, "FCM_PROJECT_ID", ""))

    s3_mode = getattr(settings, "OBJECT_STORAGE_PROVIDER", "local")
    s3_live = (
        s3_mode == "s3"
        and getattr(settings, "S3_ENDPOINT_URL", "").startswith("https://")
        and bool(getattr(settings, "S3_BUCKET", ""))
    )

    kms_mode = getattr(settings, "KMS_PROVIDER", "local_test")
    kms_live = kms_mode == "aws_kms" and getattr(settings, "KMS_ENDPOINT_URL", "").startswith("https://")

    scan_mode = getattr(settings, "MALWARE_SCANNER_PROVIDER", "disabled")
    scan_live = (
        (scan_mode == "clamav" and bool(getattr(settings, "CLAMAV_SOCKET_PATH", "")))
        or (scan_mode == "cloud_verdict" and getattr(settings, "CLOUD_SCANNER_ENDPOINT", "").startswith("https://"))
    )

    return [
        ProviderStatusEntry("fcm", fcm_mode, fcm_mode != "disabled", fcm_live),
        ProviderStatusEntry("sms_otp", sms_mode, sms_mode != "mock" or settings.ENVIRONMENT != "production", sms_live),
        ProviderStatusEntry("smtp", email_mode, email_mode != "mock" or settings.ENVIRONMENT != "production", email_live),
        ProviderStatusEntry("object_storage", s3_mode, True, s3_live),
        ProviderStatusEntry("kms", kms_mode, True, kms_live),
        ProviderStatusEntry("malware_scanning", scan_mode, scan_mode != "disabled", scan_live),
    ]

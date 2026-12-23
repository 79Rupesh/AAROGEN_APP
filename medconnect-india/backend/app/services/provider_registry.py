"""Redacted operational status summary for external provider adapters (zero secrets)."""

from __future__ import annotations

from dataclasses import dataclass
from app.core.config import settings
from app.services.provider_contracts import provider_metrics, resolve_provider_mode


@dataclass(frozen=True)
class ProviderStatusEntry:
    category: str
    mode: str
    configured: bool
    live_enabled: bool
    connectivity_ok: bool | None = None
    auth_ok: bool | None = None
    last_success_at: str | None = None
    last_failure_at: str | None = None
    last_error_code: str | None = None
    queue_backlog: int = 0
    retry_count: int = 0
    dead_letter_count: int = 0
    synthetic_accepted: bool = False
    live_accepted: bool = False


def get_provider_status_summary(
    *,
    queue_backlog: int = 0,
    queue_retries: int = 0,
    dead_letter_count: int = 0,
) -> list[ProviderStatusEntry]:
    """Returns sanitized provider availability without exposing credentials or PII."""
    snap = provider_metrics.snapshot()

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
    fcm_live = (
        fcm_mode == "fcm_v1"
        and bool(getattr(settings, "FCM_PROJECT_ID", ""))
        and bool(getattr(settings, "FCM_SERVICE_ACCOUNT_JSON", ""))
    )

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

    def _entry(cat: str, raw_mode: str, configured: bool, live_enabled: bool, is_queue: bool = False) -> ProviderStatusEntry:
        resolved = resolve_provider_mode(raw_mode)
        err_code = snap["last_error_code"].get(cat)
        last_ok = snap["last_success_at"].get(cat)
        last_fail = snap["last_failure_at"].get(cat)
        return ProviderStatusEntry(
            category=cat,
            mode=raw_mode,
            configured=configured,
            live_enabled=live_enabled,
            connectivity_ok=(True if last_ok and not last_fail else (False if last_fail else None)),
            auth_ok=(False if err_code in ("AUTH_ERROR", "UNAUTHENTICATED", "401", "403") else (True if last_ok else None)),
            last_success_at=last_ok,
            last_failure_at=last_fail,
            last_error_code=err_code,
            queue_backlog=queue_backlog if is_queue else 0,
            retry_count=snap["retries"].get(cat, 0) + (queue_retries if is_queue else 0),
            dead_letter_count=dead_letter_count if is_queue else 0,
            synthetic_accepted=bool(snap["synthetic_accepted"].get(cat, False)) or (
                resolved.value == "synthetic" and settings.ENVIRONMENT == "testing"
            ),
            live_accepted=False,
        )

    return [
        _entry("fcm", fcm_mode, fcm_mode != "disabled", fcm_live, is_queue=True),
        _entry("sms_otp", sms_mode, sms_mode != "mock" or settings.ENVIRONMENT != "production", sms_live),
        _entry("smtp", email_mode, email_mode != "mock" or settings.ENVIRONMENT != "production", email_live),
        _entry("object_storage", s3_mode, True, s3_live),
        _entry("kms", kms_mode, True, kms_live),
        _entry("malware_scanning", scan_mode, scan_mode != "disabled", scan_live),
    ]

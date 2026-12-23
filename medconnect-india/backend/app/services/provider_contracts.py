"""Explicit provider modes, normalized operation contracts, and startup validation (zero secret exposure)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import threading
from typing import Any, Protocol


class ProviderMode(StrEnum):
    DISABLED = "disabled"
    SYNTHETIC = "synthetic"
    SANDBOX = "sandbox"
    LIVE = "live"


class DeliveryStatus(StrEnum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    PROVIDER_ACCEPTED = "PROVIDER_ACCEPTED"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class RetryClass(StrEnum):
    NONE = "NONE"
    TRANSIENT = "TRANSIENT"
    RATE_LIMITED = "RATE_LIMITED"
    AUTH_ERROR = "AUTH_ERROR"
    PERMANENT = "PERMANENT"


@dataclass(frozen=True)
class ProviderOperationResult:
    """Normalized outcome returned by external or synthetic provider adapters."""

    request_id: str
    operation_id: str
    status: DeliveryStatus
    retry_class: RetryClass = RetryClass.NONE
    provider_ref: str | None = None
    error_code: str | None = None
    latency_ms: float | None = None
    synthetic: bool = False


class ProviderAdapter(Protocol):
    """Common typed protocol implemented by provider adapters."""

    @property
    def category(self) -> str: ...

    @property
    def mode(self) -> ProviderMode: ...


class _ProviderMetricsStore:
    """Thread-safe aggregate provider metrics (low-cardinality labels only, zero PII/secrets)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[str, int] = {}
        self._errors: dict[str, int] = {}
        self._retries: dict[str, int] = {}
        self._latency_ms_sum: dict[str, float] = {}
        self._callback_rejections: int = 0
        self._delivery_failures: int = 0
        self._storage_failures: int = 0
        self._last_success_at: dict[str, str] = {}
        self._last_failure_at: dict[str, str] = {}
        self._last_error_code: dict[str, str] = {}
        self._synthetic_accepted: dict[str, bool] = {}

    def record(
        self,
        category: str,
        result: ProviderOperationResult,
        *,
        retries: int = 0,
    ) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._requests[category] = self._requests.get(category, 0) + 1
            if retries > 0:
                self._retries[category] = self._retries.get(category, 0) + retries
            if result.latency_ms is not None and result.latency_ms >= 0:
                self._latency_ms_sum[category] = self._latency_ms_sum.get(category, 0.0) + float(result.latency_ms)
            if result.status in (DeliveryStatus.PROVIDER_ACCEPTED, DeliveryStatus.DELIVERED):
                self._last_success_at[category] = now_iso
                if result.synthetic:
                    self._synthetic_accepted[category] = True
            elif result.status in (DeliveryStatus.FAILED, DeliveryStatus.EXPIRED, DeliveryStatus.CANCELLED):
                self._errors[category] = self._errors.get(category, 0) + 1
                self._last_failure_at[category] = now_iso
                if result.error_code:
                    self._last_error_code[category] = result.error_code
                if category in ("fcm", "sms_otp", "smtp"):
                    self._delivery_failures += 1
                elif category in ("object_storage", "kms"):
                    self._storage_failures += 1

    def record_callback_rejection(self) -> None:
        with self._lock:
            self._callback_rejections += 1

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "requests": dict(self._requests),
                "errors": dict(self._errors),
                "retries": dict(self._retries),
                "latency_ms_sum": dict(self._latency_ms_sum),
                "callback_rejections": self._callback_rejections,
                "delivery_failures": self._delivery_failures,
                "storage_failures": self._storage_failures,
                "last_success_at": dict(self._last_success_at),
                "last_failure_at": dict(self._last_failure_at),
                "last_error_code": dict(self._last_error_code),
                "synthetic_accepted": dict(self._synthetic_accepted),
            }


provider_metrics = _ProviderMetricsStore()


def resolve_provider_mode(raw_mode: str, *, synthetic_aliases: tuple[str, ...] = ("mock", "local", "local_test")) -> ProviderMode:
    normalized = (raw_mode or "disabled").strip().lower()
    if normalized == ProviderMode.DISABLED:
        return ProviderMode.DISABLED
    if normalized == ProviderMode.SYNTHETIC or normalized in synthetic_aliases:
        return ProviderMode.SYNTHETIC
    if normalized == ProviderMode.SANDBOX:
        return ProviderMode.SANDBOX
    return ProviderMode.LIVE


def validate_provider_environment(settings_obj: Any) -> None:
    """Ensure synthetic/sandbox modes never leak into production and live modes have required credentials."""
    env = getattr(settings_obj, "ENVIRONMENT", "development")
    fcm_mode = resolve_provider_mode(getattr(settings_obj, "FCM_PROVIDER", "disabled"))
    sms_mode = resolve_provider_mode(getattr(settings_obj, "SMS_PROVIDER", "mock"))
    email_mode = resolve_provider_mode(getattr(settings_obj, "EMAIL_PROVIDER", "mock"))
    s3_mode = resolve_provider_mode(getattr(settings_obj, "OBJECT_STORAGE_PROVIDER", "local"))
    kms_mode = resolve_provider_mode(getattr(settings_obj, "KMS_PROVIDER", "local_test"))
    scan_mode = resolve_provider_mode(getattr(settings_obj, "MALWARE_SCANNER_PROVIDER", "disabled"))

    if env == "production":
        for name, mode in (
            ("FCM_PROVIDER", fcm_mode),
            ("SMS_PROVIDER", sms_mode),
            ("EMAIL_PROVIDER", email_mode),
            ("OBJECT_STORAGE_PROVIDER", s3_mode),
            ("KMS_PROVIDER", kms_mode),
            ("MALWARE_SCANNER_PROVIDER", scan_mode),
        ):
            if mode in (ProviderMode.SYNTHETIC, ProviderMode.SANDBOX):
                raise RuntimeError(f"FATAL: {name}={mode.value} is prohibited in production")

    if fcm_mode in (ProviderMode.SANDBOX, ProviderMode.LIVE):
        if not getattr(settings_obj, "FCM_PROJECT_ID", ""):
            raise RuntimeError("FCM_PROJECT_ID is required for sandbox/live FCM transport")
    if sms_mode in (ProviderMode.SANDBOX, ProviderMode.LIVE):
        if not (
            getattr(settings_obj, "TWILIO_ACCOUNT_SID", "")
            and getattr(settings_obj, "TWILIO_AUTH_TOKEN", "")
            and getattr(settings_obj, "TWILIO_FROM_NUMBER", "")
        ):
            raise RuntimeError("Twilio credentials and sender number are required for sandbox/live SMS")
    if email_mode in (ProviderMode.SANDBOX, ProviderMode.LIVE):
        if not (getattr(settings_obj, "SMTP_HOST", "") and getattr(settings_obj, "SMTP_FROM", "")):
            raise RuntimeError("SMTP_HOST and SMTP_FROM are required for sandbox/live email")
    if s3_mode in (ProviderMode.SANDBOX, ProviderMode.LIVE):
        if not (
            str(getattr(settings_obj, "S3_ENDPOINT_URL", "")).startswith("https://")
            and getattr(settings_obj, "S3_BUCKET", "")
        ):
            raise RuntimeError("HTTPS S3_ENDPOINT_URL and S3_BUCKET are required for sandbox/live S3")
    if kms_mode in (ProviderMode.SANDBOX, ProviderMode.LIVE):
        if not str(getattr(settings_obj, "KMS_ENDPOINT_URL", "")).startswith("https://"):
            raise RuntimeError("HTTPS KMS_ENDPOINT_URL is required for sandbox/live KMS")

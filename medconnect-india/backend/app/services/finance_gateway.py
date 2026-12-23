"""FINANCE-001: Exact monetary arithmetic, payment state machine, and synthetic payment gateway adapter."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import tempfile
from typing import Literal, Protocol
from uuid import UUID

from app.core.config import settings

_EPHEMERAL_SECRET_FILE = Path(tempfile.gettempdir()) / f"aarogen_testing_webhook_secret_{os.getppid()}.key"
_EPHEMERAL_SYNTHETIC_SECRET: bytes | None = None


def get_synthetic_webhook_secret() -> bytes:
    """Return explicit callback secret or isolated testing-only shared ephemeral secret (never SECRET_KEY)."""
    global _EPHEMERAL_SYNTHETIC_SECRET
    if settings.ENVIRONMENT != "testing":
        raise RuntimeError("Synthetic payment webhook secret is restricted to isolated testing")
    configured = getattr(settings, "PROVIDER_CALLBACK_SIGNING_SECRET", None)
    if configured:
        return configured.encode("utf-8")
    env_shared = os.environ.get("AAROGEN_SYNTHETIC_WEBHOOK_SECRET", "").strip()
    if env_shared:
        return env_shared.encode("utf-8")
    if _EPHEMERAL_SYNTHETIC_SECRET is not None:
        return _EPHEMERAL_SYNTHETIC_SECRET
    try:
        if _EPHEMERAL_SECRET_FILE.exists():
            raw = _EPHEMERAL_SECRET_FILE.read_bytes()
            if len(raw) >= 32:
                _EPHEMERAL_SYNTHETIC_SECRET = raw[:32]
                return _EPHEMERAL_SYNTHETIC_SECRET
        generated = secrets.token_bytes(32)
        _EPHEMERAL_SECRET_FILE.write_bytes(generated)
        _EPHEMERAL_SYNTHETIC_SECRET = generated
        return generated
    except OSError:
        _EPHEMERAL_SYNTHETIC_SECRET = secrets.token_bytes(32)
        return _EPHEMERAL_SYNTHETIC_SECRET

PaymentState = Literal[
    "CREATED",
    "PENDING",
    "AUTHORIZED",
    "CAPTURED",
    "FAILED",
    "EXPIRED",
    "CANCELLED",
    "PARTIALLY_REFUNDED",
    "REFUNDED",
]

ALLOWED_PAYMENT_TRANSITIONS: dict[str, set[str]] = {
    "CREATED": {"PENDING", "AUTHORIZED", "CAPTURED", "FAILED", "EXPIRED", "CANCELLED"},
    "PENDING": {"AUTHORIZED", "CAPTURED", "FAILED", "EXPIRED", "CANCELLED"},
    "AUTHORIZED": {"CAPTURED", "FAILED", "CANCELLED"},
    "CAPTURED": {"PARTIALLY_REFUNDED", "REFUNDED"},
    "PARTIALLY_REFUNDED": {"PARTIALLY_REFUNDED", "REFUNDED"},
    "REFUNDED": set(),
    "FAILED": set(),
    "EXPIRED": set(),
    "CANCELLED": set(),
}


def to_minor_units(amount: Decimal | int | str) -> int:
    """Converts INR Decimal (2 decimal places) to exact integer paise."""
    dec = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(dec * 100)


def from_minor_units(minor: int) -> Decimal:
    """Converts integer paise to exact 2-decimal-place INR Decimal."""
    return (Decimal(int(minor)) / Decimal(100)).quantize(Decimal("0.01"))


def can_transition_payment(current_state: str, next_state: str) -> bool:
    if current_state == next_state:
        return True
    return next_state in ALLOWED_PAYMENT_TRANSITIONS.get(current_state, set())


@dataclass(frozen=True)
class GatewayOrderResult:
    provider: str
    provider_order_ref: str
    checkout_url: str
    status: str


@dataclass(frozen=True)
class GatewayVerifyResult:
    provider: str
    provider_order_ref: str
    provider_tx_ref: str | None
    status: str
    amount_minor: int
    currency: str


@dataclass(frozen=True)
class GatewayRefundResult:
    provider: str
    provider_refund_ref: str
    status: str
    amount_minor: int


class PaymentGatewayAdapter(Protocol):
    def create_order(self, *, internal_order_id: UUID, amount_minor: int, currency: str) -> GatewayOrderResult: ...
    def verify_payment(self, *, provider_order_ref: str, amount_minor: int, outcome: str) -> GatewayVerifyResult: ...
    def create_refund(self, *, provider_tx_ref: str, amount_minor: int, refund_id: UUID) -> GatewayRefundResult: ...


class SyntheticPaymentGateway:
    """Offline TEST ONLY payment gateway simulator. Never moves real funds."""

    provider_name = "synthetic"

    def create_order(self, *, internal_order_id: UUID, amount_minor: int, currency: str = "INR") -> GatewayOrderResult:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("Synthetic payment gateway is strictly prohibited in production")
        if amount_minor <= 0 or currency != "INR":
            raise ValueError("Invalid payment order amount or currency")
        ref = f"syn_order_{internal_order_id.hex[:20]}"
        return GatewayOrderResult(
            provider=self.provider_name,
            provider_order_ref=ref,
            checkout_url=f"/finance/synthetic-checkout/{ref}",
            status="PENDING",
        )

    def verify_payment(
        self,
        *,
        provider_order_ref: str,
        amount_minor: int,
        outcome: str = "CAPTURED",
    ) -> GatewayVerifyResult:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("Synthetic payment gateway is strictly prohibited in production")
        if outcome not in {"PENDING", "AUTHORIZED", "CAPTURED", "FAILED", "EXPIRED"}:
            raise ValueError("Unsupported synthetic outcome")
        tx_ref = f"syn_tx_{hashlib.sha256(provider_order_ref.encode('utf-8')).hexdigest()[:16]}" if outcome in {"AUTHORIZED", "CAPTURED"} else None
        return GatewayVerifyResult(
            provider=self.provider_name,
            provider_order_ref=provider_order_ref,
            provider_tx_ref=tx_ref,
            status=outcome,
            amount_minor=amount_minor,
            currency="INR",
        )

    def create_refund(self, *, provider_tx_ref: str, amount_minor: int, refund_id: UUID) -> GatewayRefundResult:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("Synthetic payment gateway is strictly prohibited in production")
        if amount_minor <= 0 or not provider_tx_ref:
            raise ValueError("Invalid refund target or amount")
        return GatewayRefundResult(
            provider=self.provider_name,
            provider_refund_ref=f"syn_rfnd_{refund_id.hex[:18]}",
            status="COMPLETED",
            amount_minor=amount_minor,
        )

    @staticmethod
    def sign_webhook(raw_body: bytes, timestamp: int, secret: bytes) -> str:
        msg = f"{timestamp}.".encode("utf-8") + raw_body
        return hmac.new(secret, msg, hashlib.sha256).hexdigest()

    @staticmethod
    def verify_webhook_signature(raw_body: bytes, timestamp: int, signature: str, secret: bytes) -> bool:
        if not secret or len(secret) < 16 or not signature:
            return False
        expected = SyntheticPaymentGateway.sign_webhook(raw_body, timestamp, secret)
        return hmac.compare_digest(expected, signature.lower())

    def lookup_payment_status(
        self, *, provider_order_ref: str, amount_minor: int, observed_status: str = "PENDING"
    ) -> GatewayVerifyResult:
        return self.verify_payment(
            provider_order_ref=provider_order_ref,
            amount_minor=amount_minor,
            outcome=observed_status,
        )

    def lookup_refund_status(
        self, *, provider_refund_ref: str, amount_minor: int, observed_status: str = "COMPLETED"
    ) -> GatewayRefundResult:
        if settings.ENVIRONMENT == "production":
            raise RuntimeError("Synthetic payment gateway is strictly prohibited in production")
        if observed_status not in {"PENDING", "COMPLETED", "FAILED", "UNCERTAIN"}:
            raise ValueError("Unsupported refund status")
        return GatewayRefundResult(
            provider=self.provider_name,
            provider_refund_ref=provider_refund_ref,
            status=observed_status,
            amount_minor=amount_minor,
        )


class PaymentProviderAdapter(Protocol):
    """Provider-neutral payment adapter contract (merchant selection requires explicit approval)."""

    provider_name: str

    def create_order(self, *, invoice_id: UUID, amount_minor: int, idempotency_key: str) -> object: ...
    def lookup_payment_status(self, *, provider_order_ref: str, amount_minor: int, observed_status: str = "PENDING") -> GatewayVerifyResult: ...
    def verify_payment(self, *, provider_order_ref: str, amount_minor: int, outcome: str = "CAPTURED") -> GatewayVerifyResult: ...
    def create_refund(self, *, provider_tx_ref: str, amount_minor: int, refund_id: UUID) -> GatewayRefundResult: ...
    def lookup_refund_status(self, *, provider_refund_ref: str, amount_minor: int, observed_status: str = "COMPLETED") -> GatewayRefundResult: ...

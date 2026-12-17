"""Offline preparation of provider requests. No vendor token, SDK or network I/O."""
from dataclasses import dataclass, field
from enum import StrEnum
import os
from uuid import UUID

from app.services.notifications import Receipt, payload


class DeliveryMode(StrEnum):
    DISABLED = "disabled"
    SYNTHETIC = "synthetic"
    LIVE = "live"


@dataclass(frozen=True)
class PreparedNotice:
    channel: str
    target: UUID = field(repr=False)
    job: UUID = field(repr=False)
    body: dict = field(repr=False)


def prepare_notice(channel: str, target: UUID, fields: dict[str, str], job: UUID) -> PreparedNotice:
    """Validate the entire message. Sender credentials and destinations belong elsewhere."""
    if channel not in ("push", "sms", "email") or type(fields) is not dict:
        raise ValueError("Unsupported notice")
    if not all(isinstance(value, UUID) and value.int for value in (target, job)):
        raise ValueError("Invalid internal handle")
    try:
        ref = UUID(fields["ref"])
    except (ValueError, TypeError, AttributeError, KeyError):
        raise ValueError("Invalid notice reference") from None
    if not ref.int or fields not in (payload(ref, "en"), payload(ref, "hi")):
        raise ValueError("Unapproved notice content")
    # The FCM HTTP v1 data-only fragment omits the recipient registration token.
    # Inbox access still requires a current, authorized API session.
    if channel == "push":
        body = {"message": {"data": {"ref": str(ref)}}}
    else:
        body = {"text": fields["message"]}
    return PreparedNotice(channel, target, job, body)


class SyntheticTransport:
    """One deterministic accepted identifier for all attempts on an outbox job."""

    def submit(self, *, channel, target, payload, idempotency):
        if (os.environ.get("ENVIRONMENT") != "testing"
                or os.environ.get("INTEGRATION_JOB") != "TEST_ONLY"
                or os.environ.get("NOTICE_DELIVERY_MODE", "synthetic") != "synthetic"):
            raise RuntimeError("Synthetic delivery unavailable")
        notice = prepare_notice(channel, target, payload, idempotency)
        return Receipt("PROVIDER_ACCEPTED", "TEST_ONLY_" + notice.job.hex)


def worker_transport() -> SyntheticTransport:
    """Only the isolated worker can select the offline adapter. Live is reserved."""
    try:
        mode = DeliveryMode(os.environ.get("NOTICE_DELIVERY_MODE", "synthetic"))
    except ValueError:
        raise RuntimeError("Unknown delivery mode") from None
    if (mode != DeliveryMode.SYNTHETIC or os.environ.get("ENVIRONMENT") != "testing"
            or os.environ.get("INTEGRATION_JOB") != "TEST_ONLY"):
        raise RuntimeError("External or disabled delivery cannot start this worker")
    return SyntheticTransport()

"""Short-lived download grants. Only an opaque ID, expiry and MAC leave the server."""

from dataclasses import dataclass
import hashlib
import hmac
import json
import time
from uuid import UUID, uuid4

from app.core.config import settings


@dataclass(frozen=True)
class ReleaseScope:
    patient: UUID
    tenant: UUID
    document: UUID
    actor: UUID
    session: UUID
    role: str
    consent: UUID | None
    consent_version: int | None
    purpose: str

    def signature(self, grant: UUID, expiry: int) -> str:
        message = json.dumps(
            [
                "phr/document/download/v2",
                grant.hex,
                expiry,
                str(self.patient),
                str(self.tenant),
                str(self.document),
                str(self.actor),
                str(self.session),
                self.role,
                str(self.consent),
                self.consent_version,
                self.purpose,
            ],
            separators=(",", ":"),
        ).encode()
        return hmac.new(
            settings.SECRET_KEY.encode(), message, hashlib.sha256
        ).hexdigest()

    def issue(self) -> str:
        grant, expiry = uuid4(), int(time.time()) + 60
        return f"{grant.hex}.{expiry}.{self.signature(grant, expiry)}"

    def verify(self, token: str) -> UUID:
        try:
            if len(token) > 128:
                raise ValueError
            raw, exp, signature = token.split(".")
            grant, expiry = UUID(hex=raw), int(exp)
            if (
                grant.hex == raw
                and str(expiry) == exp
                and 0 < expiry - int(time.time()) <= 60
                and hmac.compare_digest(self.signature(grant, expiry), signature)
            ):
                return grant
        except (TypeError, ValueError):
            pass
        raise ValueError("Invalid download grant")

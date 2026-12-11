"""Offline custody boundary. The application never receives recovery key material."""

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Mapping, Protocol
from uuid import UUID

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


@dataclass(frozen=True)
class RecoveryRequest:
    request_id: UUID
    tenant: UUID
    version: int
    provider_key: str
    expires_at: int

    def message(self) -> bytes:
        return json.dumps(
            [
                "aarogen/vault2/sandbox/recover",
                str(self.request_id),
                str(self.tenant),
                self.version,
                self.provider_key,
                self.expires_at,
            ],
            separators=(",", ":"),
        ).encode()


class RecoveryCustodian(Protocol):
    def restore_missing(
        self, request: RecoveryRequest, approvers: tuple[str, ...]
    ) -> None:
        """Atomically consume the ticket, write the recovery audit with both approvers, reject revocation and restore in custody."""


def recover_missing(
    request: RecoveryRequest,
    approvals: Mapping[str, bytes],
    trusted: Mapping[str, Ed25519PublicKey],
    custodian: RecoveryCustodian,
) -> None:
    """Two independent authorized custodians sign a short-lived, exact recovery request."""
    now = int(datetime.now(timezone.utc).timestamp())
    if (
        request.version < 1
        or not now < request.expires_at <= now + 3600
        or len(approvals) != 2
    ):
        raise PermissionError("Invalid recovery authorization")
    keys = set()
    for signer, signature in approvals.items():
        key = trusted[signer]
        key.verify(signature, request.message())
        keys.add(key.public_bytes_raw())
    if len(keys) != 2:
        raise PermissionError("Independent recovery approvals required")
    custodian.restore_missing(request, tuple(sorted(approvals)))

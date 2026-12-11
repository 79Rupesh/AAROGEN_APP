"""Version identifiers resolve through an externally supplied, tenant-specific key registry."""

import base64
from dataclasses import dataclass
from typing import Any, Mapping, Protocol
from uuid import UUID

from app.phr.object_store import https_endpoint


class KeyManager(Protocol):
    def wrap(self, tenant: UUID, context: str, dek: bytes) -> dict: ...
    def unwrap(self, tenant: UUID, context: str, capsule: dict) -> bytes: ...


@dataclass(frozen=True)
class TenantKeys:
    current: int
    versions: Mapping[
        int, str
    ]  # Immutable provider key IDs. Remove disabled/revoked versions.


class ManagedKMS:
    def __init__(self, client: Any, registry: Mapping[UUID, TenantKeys]):
        https_endpoint(client.meta.endpoint_url)
        self.client, self.registry = client, registry

    def wrap(self, tenant: UUID, context: str, dek: bytes) -> dict:
        keys = self.registry[tenant]
        if type(keys.current) is not int or keys.current < 1 or len(dek) != 32:
            raise ValueError("Invalid wrapping version or DEK")
        key = keys.versions[keys.current]
        result = self.client.encrypt(
            KeyId=key, Plaintext=dek, EncryptionContext={"vault2": context}
        )
        if (
            result["KeyId"] != key
            or not isinstance(result["CiphertextBlob"], bytes)
            or not result["CiphertextBlob"]
        ):
            raise ValueError("Unexpected key identity")
        return {
            "v": keys.current,
            "blob": base64.b64encode(result["CiphertextBlob"]).decode("ascii"),
        }

    def unwrap(self, tenant: UUID, context: str, capsule: dict) -> bytes:
        version = capsule["v"]
        if type(version) is not int or version < 1:
            raise ValueError("Invalid key version")
        key = self.registry[tenant].versions[version]
        result = self.client.decrypt(
            KeyId=key,
            CiphertextBlob=base64.b64decode(capsule["blob"], validate=True),
            EncryptionContext={"vault2": context},
        )
        if result["KeyId"] != key or len(result["Plaintext"]) != 32:
            raise ValueError("Invalid data key")
        return result["Plaintext"]

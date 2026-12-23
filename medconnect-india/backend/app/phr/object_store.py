"""Private, write-once ciphertext storage. Clients are supplied by sandbox composition."""

import hashlib
import json
import logging
import re
from typing import Any, Protocol
from urllib.parse import urlsplit
from uuid import UUID

from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class ObjectStore(Protocol):
    def put(self, key: str, ciphertext: bytes) -> None: ...
    def read(self, key: str, size: int, digest: str) -> bytes: ...
    def purge(self, key: str) -> None: ...


def namespace(tenant: UUID) -> str:
    return hashlib.sha256(b"vault2/tenant/" + tenant.bytes).hexdigest()


def check_key(tenant: UUID, key: str) -> None:
    if not re.fullmatch(rf"vault2/{namespace(tenant)}/[0-9a-f]{{48}}", key):
        raise ValueError("Object outside configured tenant prefix")


def https_endpoint(url: str) -> None:
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username
        or parts.password
        or parts.fragment
        or parts.query
    ):
        raise ValueError("A private HTTPS endpoint is required")


def sdk_client(session: Any, service: str, endpoint: str, region: str) -> Any:
    """Supply a session with explicitly scoped sandbox credentials."""
    from botocore.config import Config

    https_endpoint(endpoint)
    return session.create_client(
        service,
        endpoint_url=endpoint,
        region_name=region,
        use_ssl=True,
        verify=True,
        config=Config(
            connect_timeout=3,
            read_timeout=15,
            retries={"mode": "standard", "total_max_attempts": 3},
        ),
    )


class PrivateS3Store:
    """Use a certificate-verifying SDK client with tenant-restricted credentials."""

    def __init__(
        self, client: Any, bucket: str, tenant: UUID, part_bytes: int = 8 << 20
    ):
        https_endpoint(client.meta.endpoint_url)
        if not 5 << 20 <= part_bytes <= 64 << 20:
            raise ValueError("Invalid multipart size")
        self.client, self.bucket, self.tenant, self.part_bytes = (
            client,
            bucket,
            tenant,
            part_bytes,
        )
        config = client.get_public_access_block(Bucket=bucket)[
            "PublicAccessBlockConfiguration"
        ]
        switches = (
            "BlockPublicAcls",
            "IgnorePublicAcls",
            "BlockPublicPolicy",
            "RestrictPublicBuckets",
        )
        if not all(config.get(k) is True for k in switches):
            raise ValueError("Bucket public-access block incomplete")
        if (
            client.get_bucket_policy_status(Bucket=bucket)["PolicyStatus"].get(
                "IsPublic"
            )
            is not False
        ):
            raise ValueError("Private bucket policy required")
        owners = client.get_bucket_ownership_controls(Bucket=bucket)[
            "OwnershipControls"
        ]["Rules"]
        if {"ObjectOwnership": "BucketOwnerEnforced"} not in owners:
            raise ValueError("Object ACLs must be disabled")
        policy = json.loads(client.get_bucket_policy(Bucket=bucket)["Policy"])
        resources = {f"arn:aws:s3:::{bucket}", f"arn:aws:s3:::{bucket}/*"}

        def denies_http(rule):
            targets = rule.get("Resource", [])
            return (
                rule.get("Effect") == "Deny"
                and rule.get("Principal") in ("*", {"AWS": "*"})
                and rule.get("Action") in ("s3:*", "*", ["s3:*"], ["*"])
                and resources.issubset(
                    [targets] if isinstance(targets, str) else targets
                )
                and rule.get("Condition") == {"Bool": {"aws:SecureTransport": "false"}}
            )

        if not any(denies_http(r) for r in policy["Statement"]):
            raise ValueError("Bucket HTTPS-only policy required")
        if client.get_bucket_versioning(Bucket=bucket).get("Status") != "Enabled":
            raise ValueError("Bucket versioning required")
        rules = client.get_bucket_lifecycle_configuration(Bucket=bucket)["Rules"]
        if not any(
            r.get("Status") == "Enabled"
            and r.get("Filter", {}) in ({}, {"Prefix": ""}, {"Prefix": "vault2/"})
            and r.get("Prefix", "") in ("", "vault2/")
            and 0
            < r.get("AbortIncompleteMultipartUpload", {}).get("DaysAfterInitiation", 0)
            <= 7
            for r in rules
        ):
            raise ValueError("Bucket-wide abandoned multipart cleanup required")
        if any(r.get("Status") == "Enabled" and "Expiration" in r for r in rules):
            raise ValueError(
                "Use a dedicated vault bucket without current-object expiry"
            )

    def put(self, key: str, ciphertext: bytes) -> None:
        check_key(self.tenant, key)
        digest = hashlib.sha256(ciphertext).hexdigest()
        args = dict(
            Bucket=self.bucket,
            Key=key,
            ContentType="application/octet-stream",
            Metadata={"format": "vault2", "sha256": digest},
        )
        try:
            if len(ciphertext) <= self.part_bytes:
                self.client.put_object(**args, Body=ciphertext, IfNoneMatch="*")
                return
            upload = self.client.create_multipart_upload(**args)["UploadId"]
            ref = dict(Bucket=self.bucket, Key=key, UploadId=upload)
            try:
                parts: list[dict[str, Any]] = []
                for offset in range(0, len(ciphertext), self.part_bytes):
                    number = len(parts) + 1
                    result = self.client.upload_part(
                        **ref,
                        PartNumber=number,
                        Body=ciphertext[offset : offset + self.part_bytes],
                    )
                    parts.append({"PartNumber": number, "ETag": result["ETag"]})
                self.client.complete_multipart_upload(
                    **ref, MultipartUpload={"Parts": parts}, IfNoneMatch="*"
                )
            except Exception:
                try:
                    self.client.abort_multipart_upload(**ref)
                except Exception:
                    # Bucket lifecycle also handles abandoned/indeterminate uploads.
                    logger.warning("Failed to abort multipart upload during cleanup")
                raise
        except ClientError as exc:
            if exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 412:
                raise
            self.read(
                key, len(ciphertext), digest
            )  # An identical, completed prior attempt is safe.

    def read(self, key: str, size: int, digest: str) -> bytes:
        check_key(self.tenant, key)
        result = self.client.get_object(Bucket=self.bucket, Key=key)
        body = result["Body"]
        try:
            if (
                result.get("Metadata") != {"format": "vault2", "sha256": digest}
                or result.get("ContentLength") != size
                or result.get("ContentType") != "application/octet-stream"
            ):
                raise ValueError("Invalid object metadata")
            data = body.read(size + 1)
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Invalid encrypted object")
            return data
        finally:
            body.close()

    def purge(self, key: str) -> None:
        check_key(self.tenant, key)
        paginator = self.client.get_paginator("list_object_versions")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=key):
            for item in [*page.get("Versions", []), *page.get("DeleteMarkers", [])]:
                if item["Key"] == key:
                    self.client.delete_object(
                        Bucket=self.bucket, Key=key, VersionId=item["VersionId"]
                    )

    def presigned_read_url(self, key: str, *, ttl_seconds: int = 120) -> str:
        """Generates a short-lived (<=300s) HTTPS presigned download URL for an authorized object."""
        check_key(self.tenant, key)
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 300:
            raise ValueError("Presigned URL TTL must be between 1 and 300 seconds")
        url = self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=ttl_seconds,
        )
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValueError("Presigned URL must use HTTPS")
        return url

# VAULT-002 private storage adapter

`PrivateS3Store` takes an explicitly configured bucket, scoped SDK client and tenant. The sandbox supplies a store per tenant. The included SDK factory uses certificate verification, an explicit HTTPS endpoint and region, bounded timeouts and standard retries. Sandbox composition must supply scoped credentials through its provider session. The repository contains no VAULT cloud account or credential configuration. The optional SDK dependency is listed in `backend/requirements-vault-sandbox.txt`.

## Required bucket behavior

| Control | Adapter behavior |
| --- | --- |
| Private access | Requires all four public-access-block switches, a non-public bucket policy and bucket-owner-enforced object ownership. No ACL or signed URL is issued. |
| Transport | Requires HTTPS and a bucket policy explicitly denying insecure transport on both bucket and object ARNs. Compatible providers must expose equivalent checkable controls under the supported API contract. |
| Tenant boundary | Validates the hashed tenant prefix before each read, put or purge. Keys contain 24 random bytes after the prefix. Deployment must also restrict credentials to the specific bucket and prefix, including list/version operations. |
| Lifecycle | Requires versioning and an enabled incomplete-multipart cleanup rule covering all vault keys, within seven days. Current-version expiration is rejected for this dedicated bucket. Backup and noncurrent-version retention require independent provider review. |
| Object metadata | Uses opaque ciphertext with binary media type, format marker and ciphertext SHA-256. On read, metadata, length and digest must match the database manifest. Every response body is closed. |
| Bounded uploads | The default plaintext maximum is 10 MiB, configurable up to 64 MiB. PDF, JPEG and PNG require matching magic bytes. The HTTP layer also bounds the encoded request including the JSON envelope overhead. |
| Interruption | Single writes and multipart completion use conditional creation. A 412 must verify the existing ciphertext. Multipart failure triggers an abort. Bucket lifecycle covers abandoned parts if an abort or its response is lost. |
| Deletion | Historical patient uploads can be deleted by their owner once retention and hold allow it. A committed tombstone removes access first. Exact-key version IDs and delete markers are purged before the capsule is cleared. A second DELETE completes a failed purge. Provider-originated records require a separate disposition policy. |

Object writes use the binary ciphertext, including the GCM tag. The default multipart threshold and part size are 8 MiB. The same encrypted outbox can replay an interrupted upload. Idempotency concerns a single logical request, and independent uploads receive independent keys. S3-compatible services vary in policy, conditional completion, version deletion and lifecycle behavior. A provider that cannot pass preflight needs a reviewed adapter before onboarding.

[Adapter implementation](../backend/app/phr/object_store.py) · [S3 multipart behavior](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html) · [S3 version deletion](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeletingObjectVersions.html)

# Private object storage review

The audit followed the upload from the authenticated PHR route through its database outbox, then through `PrivateS3Store`. The SDK client was exercised offline. No account, bucket, credentials or public URLs were supplied.

| Control | Evidence and limit |
| --- | --- |
| Private bucket | Construction checks all four public access switches, policy public status, bucket-owner-enforced ownership, an explicit insecure-transport deny for bucket and object ARNs, versioning and cleanup of abandoned multipart uploads. An unrelated lifecycle prefix fails preflight. Actual provider IAM enforcement and drift after construction require a credentialed acceptance run. |
| Naming and access | A fresh 24-byte random suffix sits under the hash of the tenant UUID. Wrong-tenant reads, puts and purges stop before the SDK call. A document identifier alone cannot obtain a grant. Changing the document or patient invalidates authorization. |
| Multipart | Ciphertext larger than the configured part size (8 MiB by default) is split into numbered parts. The contract tests injected a part timeout, checked abort and retried to conditional completion. If abort also fails, cleanup depends on the enforced lifecycle policy. |
| Idempotency | The durable staged ciphertext is reused after an interrupted put or missed acknowledgement. Conditional conflicts verify expected ciphertext before success. Three concurrent uploads with one request key create one document and one object. Changed content under the same key is rejected. |
| Reads and versions | Size, content type, format marker and ciphertext digest are checked against the trusted manifest. Missing, short, corrupted and timed-out reads release no document. The response stream closes on short reads. The manifest identifies immutable ciphertext by key and digest. The adapter reads the current version and fails closed on mismatched bytes. |
| Deletion | Only an eligible patient owner may delete a patient upload. The committed tombstone precedes remote deletion. Holds, retention, provider failure and exact-version deletion are tested. Version IDs and delete markers are individually removed for the exact key. A denied version deletion leaves a retryable operation. |

The sandbox exercises SDK contracts and in-memory ciphertext stores. Multi-region consistency, vendor-specific version retention, credential-level prefix permissions and actual lifecycle execution remain external acceptance items. [Storage tests](../backend/tests/test_vault_002_verify_storage.py) · [Concurrency and recovery matrix](AAROGEN_VAULT_002_VERIFY_FAILURE_MATRIX.md)

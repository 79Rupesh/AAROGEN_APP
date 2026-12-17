# AAROGEN GATEWAY 002 LOCAL QUEUE

13 December 2026 · TEST ONLY · Production BLOCKED

## M · Recovery and privacy

Use `lab-gateway/aarogen_gateway/delivery.py` with a private application directory on a local drive. Test runs use new directories in the current user's temporary profile. Keep the DPAPI envelope and SQLite directory under a restricted service-account ACL. No production location is configured. Directory creation requests owner-only mode. Link and junction checks guard the queue, and non-Windows directories must be owner-only.

Outbox uses BEGIN IMMEDIATE, SQLite FULL synchronous mode, trusted_schema disabled and authenticated AES-GCM with fresh nonces and route/digest additional data. A binding sentinel catches a wrong queue key. Metadata including digests, lease state and timing is visible. Raw source bytes, acknowledgments and credentials are never stored in plaintext in the database. No copy of patient demographics is created.

Default active capacity is 256, configurable in the test library up to 10000. Oversized frames are rejected. Bounded malformed input is retained encrypted as INVALID, outside the retry set. Failed intake must stop and alert the test operator. Full-disk exceptions roll back. Integrity errors, wrong keys and invalid ciphertext fail closed. Never reset the directory on failure. Preserve the encrypted evidence for authorized recovery.

The worker claims a 60-second lease and fences stale completions. After authenticated acknowledgment, the payload is cleared and an encrypted receipt retained. Acknowledged entries are pruned on subsequent intake by a one-day age and a count bound. Undelivered records are never silently purged. The local metadata log rolls at 4096 events and is not the authoritative audit. No secure erasure guarantee applies to filesystem copies or journals. Final retention and backup policy need approval.

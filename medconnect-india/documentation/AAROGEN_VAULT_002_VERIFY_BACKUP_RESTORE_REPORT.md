# Backup and restore verification

The existing integration test created an encrypted synthetic object archive and a real custom-format dump of `phr_sandbox`. The catalog dump was protected using a separate ephemeral AES-GCM backup key. A truncated encrypted dump failed authentication before restoration. The valid dump was decrypted in memory and piped to `pg_restore` in a second temporary database named `vault_restore_<random>`. The restore used the restricted destination role to rebuild object custody from its own catalog. Reopening the recovered object returned exactly the original bytes.

| Condition | Expected recovery behavior |
| --- | --- |
| Missing trusted manifest, nonce or wrapped capsule | The object alone cannot recover the document or demonstrate its patient, provider and consent binding. Reconcile the matching catalog snapshot. |
| Wrong, destroyed or revoked KEK version | Restore fails before verified publication. Recovery requires an authorized matching KEK or a separately verified matching rewrapped capsule. A destroyed key without a recoverable authorized copy makes decryption impossible. |
| Missing or corrupted object | Missing reads, digest mismatch or invalid GCM tag stop restoration. A different verified backup copy is required. |
| Partial two-document archive | The absent manifest's object cannot be restored. Once the omitted ciphertext is archived, the complete set restores and both documents reopen successfully. |
| Interruption following remote write | An ambiguous remote outcome can leave the correct immutable ciphertext in the destination. Retrying verifies the sealed content. Repeating a successful restore produces the same key, ciphertext and plaintext digest. |
| Snapshot predates a revocation, deletion or hold | Keep the restored environment offline. Reconcile newer authoritative state and the expected object inventory before enabling reads. The sandbox implements per-object verification. It lacks an automated whole-backup completeness and tombstone-replay activation gate. |

The test validates logical recovery and consistency. It does not measure provider RPO/RTO, validate regional replication, prove durable custody of an external backup key or rehearse production data. [Independent restore tests](../backend/tests/test_vault_002_verify_backup_restore.py) · [Real PostgreSQL restore drill](../backend/tests/test_vault_002_api.py)

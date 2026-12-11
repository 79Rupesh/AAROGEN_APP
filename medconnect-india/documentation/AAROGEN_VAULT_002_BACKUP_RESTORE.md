# VAULT-002 backup and restore

A usable recovery point includes the trusted PHR catalog, encrypted objects, tenant/version KEK inventory, independent metadata-backup key, consent and session state, and deletion/hold history. Object storage alone cannot recover patient access or the encrypted document.

## Sandbox rehearsal

1. A trusted custody caller acquires the document and envelope locks and confirms the stored, undeleted state. It reads and verifies the object, copies ciphertext to an independent store and verifies the copy. The database audit and snapshot identify the authorized catalog binding. Ciphertext and capsule are sufficient only when an allowed KEK is recoverable.
2. The isolated test dumps the real `phr_sandbox` schema and data with PostgreSQL custom-format `pg_dump`. It encrypts that metadata dump in memory with a separate synthetic backup key. The test restores the decrypted stream through stdin to `pg_restore` in a second temporary database. Plaintext document or metadata dump files are unnecessary.
3. The destination object store starts empty. The restored catalog supplies the nonce, capsule, digest, provenance and immutable object key. The restore checks ciphertext length/digest, KMS context, GCM tag, plaintext digest and file signature before conditional write. It reopens and verifies the restored object. A corrupted existing destination fails the immutable-write check and requires an isolated clean destination.
4. The tests also remove objects and keys, corrupt backup bytes, rotate the document capsule, revoke the old KEK, and exercise controlled recovery in a mock custodian. A snapshot with an old capsule needs an explicitly permitted old key or a verified, newer matching capsule.

## Operator recovery boundary

Use an isolated destination with routing disabled. Restore consistent catalog and object checkpoints, then replay newer revocations, deletion tombstones, legal holds and applicable retention changes from an independent, authoritative log. Verify counts of stored, staged, pending-deletion and quarantined objects. Reconcile each stored manifest, verify the recovered digest and reapply forced RLS and restricted grants. Resume staged writes with the original idempotency request and retry pending purges. Before enabling downloads, verify current accounts, sessions, consent and scanning state.

The rehearsal covers one synthetic catalog snapshot and independent ciphertext stores. These tables reference external users, clinical records and labs through identifiers. Production recovery also needs the authoritative application database and secrets under separate custody. Measure backup coverage, restore duration, retention enforcement, immutable backup access and cross-region recovery with the selected providers. Provider KEKs must remain recoverable for the required backup window.

[Custody operations](../backend/app/phr/vault_maintenance.py) · [Database rehearsal](../backend/tests/test_vault_002_api.py)

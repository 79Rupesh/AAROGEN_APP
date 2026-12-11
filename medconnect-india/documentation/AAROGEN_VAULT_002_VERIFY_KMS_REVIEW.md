# KMS and recovery review

The managed adapter resolves a KEK from the configured tenant's external version registry. The vault persists a wrapped capsule, version, nonce and ciphertext digest. The sandbox database schema contains no plaintext KEK or signing private key column. Synthetic signing keys and wrapping keys exist in test-process memory only. An in-memory mock is sufficient for round trips and failure injection. These tests do not establish managed-provider custody.

| Finding | Change or test |
| --- | --- |
| Wrap accepted a malformed current version or a non-256-bit DEK | Validate both before the SDK call and require a nonempty binary wrapped response with the expected key identifier. |
| Recovery callback lacked the identity of the two verified approvers | Pass the two signer identifiers to the external custodian after checking both Ed25519 signatures, approval expiry, request context and distinct public-key material. |
| Single-thread recovery proof did not cover concurrent claims or audit rollback | A separate, temporary SQLite custody fixture commits recovery of a synthetic key handle and its audit in one transaction. Four simultaneous submissions yield one recovery and one audit. An injected audit-write failure rolls back the handle. The existing encrypted-escrow test separately exercises actual restored mock key material. |
| Key substitution, revocation and old backups | Wrong tenant/version resolution, wrong binding, disabled or absent mock KEKs and timeouts deny unwrap. Rotation rewraps the DEK, verifies the new capsule and retains the same document ciphertext. Old and new catalog snapshots require the corresponding authorized key version. |

Recovery is a trusted offline interface. The separate fixture models the required custody transaction. A real custodian must implement durable idempotency, an immutable audit, independently managed trust roots, correct registry matching, revoked-key rejection and provider-specific key recovery. No HTTP recovery route is installed. [Independent KMS tests](../backend/tests/test_vault_002_verify_kms.py) · [Approval check](../backend/app/phr/key_recovery.py)

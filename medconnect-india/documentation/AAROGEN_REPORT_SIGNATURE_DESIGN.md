# Report signature and storage

A pathologist enrolls an Ed25519 public key with proof of possession. The report signing route checks verification status and the enrolled key, validates the signed payload and stores the signer, hash, signature and timestamp. Amendments refer to the previous report and retain its bytes. The patient uses a separate recipient key to decrypt the encrypted PDF. Doctor access also depends on current consent and a doctor-specific key capsule.

New report payloads use PostgreSQL. Legacy file-backed payloads remain readable. Preserve both during migration. Before production, establish non-exportable signing-key custody, rotation and revocation procedures and test private object storage, integrity checks and restore with real deployment keys. See [signing and release code](../backend/app/api/v1/diagnostics.py) and [the end-to-end clinical test](../backend/tests/test_clinical_core.py).

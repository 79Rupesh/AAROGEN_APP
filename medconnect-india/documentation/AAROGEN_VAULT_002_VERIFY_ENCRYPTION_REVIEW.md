# Encryption and compatibility review

No defect was found in the shared AES-256-GCM primitives. The clinical encryption, signing and report writer files were preserved. The independent checks exercised the public vault interface and two individual integrity gates.

- New writes generate a 32-byte DEK, a fresh 96-bit nonce and an independent random storage key. The canonical AAD binds the tenant, patient, document, record, version, provenance, MIME type, byte count, digest and object key. Both GCM and the KMS context depend on this binding.
- Incorrect same-length nonces and a different valid-length DEK fail AEAD verification. The previous tag test updates the expected ciphertext digest after changing the tag, so it reaches GCM verification. Tests also reject wrong document/tenant metadata, truncated ciphertext, corrupt capsules and invalid digest metadata.
- The independent plaintext test injects a wrong same-length return after decryption. The separate plaintext SHA-256 check rejects it. Provider and integrity errors yield generic errors at the API and never include document bytes.
- The legacy test writes one synthetic PHR-001 document under its original versioned tenant wrap, reads it through a fresh grant, and compares the encrypted file before and after. Legacy download still requires a clean scan, even when its historic database row is marked CLEAN. The new structural parser applies to **new seals**. Existing authenticated ciphertext is readable under its original format.
- The existing clinical doctor-key regression separately exercises patient-to-doctor key wrapping, signed report retrieval, consent and tamper denial using synthetic data. The test's model import alias changed to eliminate a collection warning.

The performance probe measures a seal and authenticated open from the same process at three sizes up to the configured default maximum. It reports Python allocations and elapsed time. It excludes native allocator peaks and parser-child RSS. Files are buffered in memory and returned only after verification. [Measurement output](AAROGEN_VAULT_002_VERIFY_FAILURE_MATRIX.md) · [Encryption tests](../backend/tests/test_vault_002_verify_encryption.py)

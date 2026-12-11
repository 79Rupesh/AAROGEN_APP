# VAULT-002 encryption review

| Format | Verified behavior |
| --- | --- |
| PHR-001 local object | Reads the original JSON ciphertext, nonce, digest and versioned tenant-wrapped DEK. The reader checks the patient directory and generated filename, recorded nonce, plaintext length, MIME signature and catalog SHA-256. The sandbox requires a fresh clean scan for every legacy release because a historical CLEAN row could have been created without a scanner. The synthetic legacy file was read without rewriting its bytes. |
| VAULT-002 object | Reuses the existing DEK generator and AES-GCM implementation with a fresh 96-bit nonce. The stored binary ciphertext includes the 128-bit authentication tag. The document format, object key, tenant, patient, document, record, version, provenance, MIME type, plaintext length and SHA-256 digest are canonicalized as AAD. The KMS context is derived from the same bytes. |
| Existing diagnostic report | The clinical report writer, signature/canonical payload, patient/doctor key capsules, browser formats and clinical storage paths are outside the new writer. The existing doctor report-key integration and crypto suite ran on synthetic reports. Browser UI acceptance from AUTH-003 remains historical evidence. |

The reader checks ciphertext metadata and SHA-256, verifies authenticated decryption, and recomputes plaintext length, signature and SHA-256 before release. The invalid-tag test deliberately updates the expected ciphertext digest after changing the tag, so this test reaches the AEAD check. Tenant, patient, document, version, provenance and content metadata substitution are exercised independently.

Patient authorization takes place before document decryption. The implementation decrypts to bounded process memory and releases only after the final authorization and audit commit. Scan retry and trusted backup verification can decrypt internally without a patient download. Python memory buffers cannot provide guaranteed physical zeroization. Provider and process memory controls remain part of the deployment review.

[Reused crypto](../backend/app/core/crypto.py) · [Legacy reader](../backend/app/phr/storage.py) · [New envelope](../backend/app/phr/vault.py) · [Test evidence](AAROGEN_VAULT_002_SECURITY_TEST_REPORT.md)

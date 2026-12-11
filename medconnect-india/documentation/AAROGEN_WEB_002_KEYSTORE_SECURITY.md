# AAROGEN — WEB-002 Keystore Security

## 1. Security Guarantees Verified
- **Zero Plaintext Persistence:** Private keys are never written to `localStorage`, `sessionStorage`, `IndexedDB`, or `Cache Storage`. Only the PBKDF2-HMAC-SHA256 (`600,000` iterations) + AES-256-GCM encrypted `EncryptedVaultEnvelope` is persisted.
- **Zero Backend Key Transmission:** `PUT /api/v1/patients/me/public-key` receives only the 32-byte Base64 X25519 `publicKey`.
- **Honest Backup Posture:** The UI explicitly informs the patient that the server never stores their private key or keystore backup, and prompts local encrypted `.json` export.
- **Fail-Closed Validation:** Rejects wrong passphrases, malformed JSON, out-of-bounds PBKDF2 iteration counts, wrong salt/IV/key lengths, revoked keys (`REVOKED`), and public-key mismatches.
- **Volatile Memory Hygiene:** `lockVault()`, `AuthContext.logout()`, `selectVaultOwner()`, and `EncryptedReportViewerModal` `finally` blocks zero `Uint8Array` private key copies with `.fill(0)`.

# AAROGEN — SECURITY-002 Cryptography & Secrets

- **Asymmetric & Symmetric Protocols:** X25519 key wrapping + AES-256-GCM document encryption + Ed25519 digital signatures + SHA-256 digests (`@noble/curves` / `@noble/hashes` in `frontend-vite`, Dart `report_crypto` in `apps/android`, Python `cryptography` in `backend`).
- **Keystore & Credential Storage:**
  - Web: PBKDF2/AES-GCM encrypted browser keystore (`frontend-vite`); zero plaintext private keys in `localStorage`.
  - Android: `flutter_secure_storage` / Android Keystore (`apps/android`).
  - Desktop: Windows DPAPI scoped encryption + HMAC (`apps/desktop/src-tauri/src/security.rs`, verified by `scoped_dpapi_roundtrip_and_tampering`).
  - Lab Gateway: Windows DPAPI-sealed SQLite outbox + Ed25519 keypair (`lab-gateway`).
- **Clean Source Export Hygiene:** `scripts/test_export_clean_source.py` (`3 passed, 73 subtests passed`) enforces exclusion of `.env`, private keys, raw `pgdata`, logs, and build caches from `D:\AarogenDev\hp-local\AAROGEN-SECURITY-002-source.zip`.

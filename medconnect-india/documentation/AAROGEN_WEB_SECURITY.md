# AAROGEN SECURITY-001 — Web & Cryptographic Security

## Web Security (`AAROGEN_WEB_SECURITY`)
- **Session & Storage:** Both `frontend/` (Next.js) and `frontend-vite/` use `HttpOnly` cookies + `X-CSRF-Token` without storing auth tokens or plaintext private keys in `localStorage`.
- **Service Worker & Cache (`frontend/public/sw.js`):** Verified by `offline-cache-privacy.spec.ts` to exclude authenticated responses, APIs, HTML, and query-string URLs.
- **Supply Chain:** `npm audit --omit=dev` exited `0` (`0` production vulnerabilities) on both `frontend-vite/` and `frontend/`.

## Cryptographic Security (`AAROGEN_CRYPTO_SECURITY`)
- **Algorithms Preserved:** X25519 key wrapping + AES-256-GCM medical report encryption, Ed25519 report signatures, SHA-256 PDF digest verification, PBKDF2-HMAC-SHA256 browser/Android keystores, and Argon2id password hashing.
- **Audit Redaction Integrity:** `logging.py` (`(?<![A-Za-z0-9])`) and `audit.py` preserve canonical UUIDs in `AuditEvent.details` while redacting phones, Aadhaar, Health IDs, emails, Bearer JWTs, and secrets.

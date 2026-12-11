# AAROGEN — WEB-002 Security Tests

## 1. Automated Security & Crypto Verification (`frontend-vite/src/test/`)
- `web002IntegrationCrypto.test.tsx` (7 tests):
  - Valid X25519 + HKDF-SHA256 + AES-256-GCM + Ed25519 + SHA-256 PDF round-trip.
  - Invalid Ed25519 signature rejected (fail-closed).
  - Corrupted PDF SHA-256 digest rejected (fail-closed).
  - Missing pathologist public key and `REVOKED` signing key rejected.
  - Wrong / rotated recipient X25519 private key rejected.
  - `EncryptedReportViewerModal` end-to-end decryption and `URL.revokeObjectURL` cleanup on unmount.
  - Explicit error handling when `/patients/reports/{id}/encrypted` returns `503`.
- Combined with `web002VerifySecurity.test.tsx` (6 tests), `web002PatientPortal.test.tsx` (7 tests), `portals.test.tsx` (3 tests), `phr.test.tsx` (3 tests), `apiClient.test.ts` (3 tests), and `navigation.test.ts` (2 tests).

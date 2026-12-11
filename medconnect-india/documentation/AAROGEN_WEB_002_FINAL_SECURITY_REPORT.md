# AAROGEN — WEB-002-FINAL-VERIFY Security Report

## 1. Frontend & Session Security (`frontend-vite/`)
- **No `localStorage` Auth Tokens:** `Select-String` across `frontend-vite/src/**/*.ts*` confirmed `0` occurrences of `localStorage`.
- **HttpOnly Cookie + CSRF Protection:** `AuthContext.tsx` and `client.ts` rely on `credentials: "include"`, `csrf_token` cookie presence (`hasSessionCookie()`), `X-CSRF-Token` header on mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`), single-flight `/auth/refresh` on `401`, and a 15-minute client inactivity logout timer.
- **Cross-Portal Isolation:** `ProtectedRoute` and `web002VerifySecurity.test.tsx` verify unauthenticated users redirect to `/login` and non-patient staff are redirected away from `/patient`.

## 2. Backend & PostgreSQL RLS Isolation
- **Route Boundary (`backend/app/api/v1/router.py`):** Only `billing`, `clinical_entries`, `health`, `auth`, `laboratories`, `resources`, `patients`, `diagnostics`, `inventory`, `consent`, `doctors`, and `qc` are mounted. `app.phr` (`PHR-001` / `VAULT-002`) and `branch_sandbox` are NOT mounted.
- **PostgreSQL 18.4 Parity Verification (`run_parity.py --vault002`):**
  - Ran 98 tests (`tests/test_vault_002.py`, `tests/test_vault_002_api.py`, `tests/test_phr_001.py`, `tests/test_crypto.py`, `tests/test_doctor_key_rewrapping.py`, `tests/test_multitenant_rls.py`, and all 9 `tests/test_vault_002_verify_*.py` suites) against isolated PostgreSQL 18.4 (`aarogen_auth004_test`, schema `phr_sandbox`).
  - **98 passed, 0 failed, 0 errors, 0 skipped.**
  - Verified `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 3. Cryptography & VAULT-002 Controls
- **Protocol (`frontend-vite/src/lib/crypto/reportCrypto.ts`):** `@noble/curves` (`x25519`, `ed25519`) + `@noble/hashes` (`hkdf`, `sha256`) with `salt=zeros(32)`, `info="medconnect-dek-encapsulation"`, WebCrypto AES-256-GCM, and SHA-256 PDF digest verification.
- **Fail-Closed Guarantees:** Rejects `signer_key_status === "REVOKED"`, missing `signer_public_key_hex` or `signature_ed25519`, invalid Ed25519 signatures, wrong/rotated X25519 private keys, GCM auth failures, and SHA-256 mismatches. Zeroes transient `sharedSecret`, `kek`, `dek`, and private key buffers in `finally`. Revokes `URL.createObjectURL` on modal close/unmount.
- **Keystore Gap:** `frontend-vite/` does not yet include encrypted browser keystore backup/recovery (`frontend/src/lib/keystore.ts`).

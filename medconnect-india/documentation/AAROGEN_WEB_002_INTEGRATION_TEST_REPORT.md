# AAROGEN — WEB-002-INTEGRATION Test Report

## 1. `frontend-vite` Checks (Executed After Final Edits)
- `npm run typecheck` (`tsc --noEmit`): **Passed** (`exit code 0`, 0 errors).
- `npm run lint` (`eslint .`): **Passed** (`exit code 0`, 0 errors, 0 warnings).
- `npm run build` (`tsc -b && vite build`): **Passed** (`exit code 0`, 1648 modules transformed, `dist/assets/index-Cpn9eE8m.js` 405.77 kB).
- `npm test` (`vitest run`): **Passed — 7 test files passed, 31 tests passed**:
  - `src/test/navigation.test.ts` (2 tests)
  - `src/test/apiClient.test.ts` (3 tests)
  - `src/test/phr.test.tsx` (3 tests)
  - `src/test/portals.test.tsx` (3 tests)
  - `src/test/web002PatientPortal.test.tsx` (7 tests)
  - `src/test/web002VerifySecurity.test.tsx` (6 tests)
  - `src/test/web002IntegrationCrypto.test.tsx` (7 tests): X25519 + HKDF-SHA256 + AES-256-GCM + Ed25519 + SHA-256 PDF round-trip, tampered signature rejection, corrupted digest rejection, missing/revoked key rejection, wrong/rotated private key rejection, `EncryptedReportViewerModal` decryption + `URL.revokeObjectURL` cleanup on unmount, and `503` unavailable handling.

## 2. Next.js `frontend/` Regression Check
- `npx tsc --noEmit` & `npm run lint`: **Passed** (`exit code 0`, `✔ No ESLint warnings or errors`).

## 3. PostgreSQL Parity Runner (`run_parity.py --vault002`)
- Initial check without `PG_BINDIR` exited `1` because `C:\Program Files\PostgreSQL\18` only contained `data/`; PostgreSQL 18.4 server binaries (`pg_ctl.exe`, `initdb.exe`) are installed at `D:\Program Files\PostgreSQL\18\bin`.
- After installing missing `pypdf` (`pypdf-7.3.1`) for `app.phr.file_validation` and setting `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'`, `python -u test/run_parity.py --vault002` **Passed** (`exit code 0`):
  - **PostgreSQL:** `18.4` (`aarogen_auth004_test`, schema `phr_sandbox`, Alembic `0001_initial` -> `0019_numeric_health_ids`).
  - **Suites executed:** `tests/test_vault_002.py`, `tests/test_vault_002_api.py`, `tests/test_phr_001.py`, `tests/test_crypto.py`, `tests/test_doctor_key_rewrapping.py`, `tests/test_multitenant_rls.py`, and `tests/test_vault_002_verify_*.py` (`antivirus`, `authorization`, `backup_restore`, `concurrency`, `encryption`, `failures`, `kms`, `rls`, `storage`).
  - **Result:** **`98 passed, 4 warnings in 104.36s (0:01:44)`** (`0` failed, `0` errors, `0` skipped).
  - **Isolation Snapshot:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 4. Production Isolation Verification
- `PROD_OPS: 127`
- `EXPOSED_SANDBOX_ROUTES: []`
- `EXPOSED_SANDBOX_TABLES: []`

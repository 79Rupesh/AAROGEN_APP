# AAROGEN — WEB-003 Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npm test`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`, 0 errors)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1708 modules transformed`, `dist/assets/index-C3UwBzma.js 497.51 kB`, `12.57s`)**
- `npm test` (`vitest run`): **Passed (`exit code 0`, `Test Files 9 passed (9)`, `Tests 44 passed (44)`, `22.51s`)**, including 5 Doctor Portal suites in `src/test/web003DoctorPortal.test.tsx`:
  - Doctor route protection (unauthenticated & non-doctor patient).
  - Unverified doctor status accuracy & no fabricated appointments.
  - Health ID lookup & consent request submission (`POST /doctors/consent-requests`).
  - Consultation, Prescription & Lab Order submission via mounted endpoints.
  - Doctor PoP MAC (`computeDoctorKeyPopMac`), Doctor keystore lock/unlock, and fail-closed `/doctors/reports/{id}/capsule` X25519 + Ed25519 + SHA-256 decryption.

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**.

## 3. PostgreSQL 18.4 Parity & Crypto Suite (`run_parity.py --vault002`)
Command: `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'; python -u test/run_parity.py --vault002`
- **Passed (`exit code 0`, `98 passed, 4 warnings in 138.61s (0:02:18)`, 0 failed, 0 errors, 0 skipped)**.
- **Isolation Check:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`

# AAROGEN — WEB-003-FIX Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npm test`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1708 modules transformed`, `dist/assets/index-B6H4WSZm.js 500.42 kB`, `1m 33s`)**
- `npm test` (`vitest run`): **Passed (`exit code 0`, `Test Files 11 passed (11)`, `Tests 51 passed (51)`, `35.49s`)**, including:
  - `src/test/web003FixPatientLookup.test.tsx` (3 suites): missing/invalid Health IDs rejected locally, `404`/`409` non-leaking responses, `403`/`401` denial, and unapproved record-access block.
  - `src/test/web003DoctorPortal.test.tsx` (5 suites): asserts `POST /doctors/consent-requests` is used and `/patients/lookup` is never called.
  - `src/test/web003VerifySecurity.test.tsx` (4 suites).

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**.

## 3. PostgreSQL 18.4 Parity & Crypto Suite (`run_parity.py --vault002`)
Command: `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'; python -u test/run_parity.py --vault002`
- **Passed (`exit code 0`, `98 passed, 4 warnings in 125.24s (0:02:05)`, 0 failed, 0 errors, 0 skipped)**.
- **Isolation Check:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`

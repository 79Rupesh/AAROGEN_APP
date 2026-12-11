# AAROGEN — WEB-003-VERIFY Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npm test`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1708 modules transformed`, `dist/assets/index-C3UwBzma.js 497.51 kB`, `55.56s`)**
- `npm test` (`vitest run`): **Passed (`exit code 0`, `Test Files 10 passed (10)`, `Tests 48 passed (48)`, `51.47s`)**, including `src/test/web003DoctorPortal.test.tsx` (5 tests) and `src/test/web003VerifySecurity.test.tsx` (4 negative security suites).

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**.

## 3. PostgreSQL 18.4 Parity & Crypto Suite (`run_parity.py --vault002`)
Command: `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'; python -u test/run_parity.py --vault002`
- **Passed (`exit code 0`, `98 passed, 4 warnings in 186.54s (0:03:06)`, 0 failed, 0 errors, 0 skipped)**.
- **Isolation Check:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 4. Playwright Mobile, Tablet & Desktop Verification
- **Passed (`exit code 0`)** across all 10 `/doctor/*` routes on `375x812` (mobile), `768x1024` (tablet), and `1280x800` (desktop) (`30/30` checks: `0` horizontal overflows, `skip-link`, `main#main-content`, and mobile menu button verified).

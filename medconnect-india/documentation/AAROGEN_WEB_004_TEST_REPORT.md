# AAROGEN — WEB-004 Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npx vitest run --maxWorkers=2 --testTimeout=15000`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`, 0 errors)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1715 modules transformed`, `dist/assets/index-DQ34UgT_.js 542.05 kB`, `7.55s`)**
- `vitest run --maxWorkers=2 --testTimeout=15000`: **Passed (`exit code 0`, `Test Files 12 passed (12)`, `Tests 57 passed (57)`, `46.35s`)**, including 6 role & security suites in `src/test/web004LabPortal.test.tsx`:
  - `LAB_ADMIN` dashboard + small-cell suppression (`<5 (Suppressed)`).
  - `BRANCH_ADMIN` unpaid-only invoice void with mandatory reason + paid invoice protection.
  - `RECEPTIONIST` phone lookup (`POST /patients/lookup`), QR resolve (`POST /patients/qr/resolve`), and order creation.
  - `TECHNICIAN` sample collection, bench review, and separation of duties (signing disabled).
  - `PATHOLOGIST` personal Ed25519 key enrollment (private key never transmitted) + result verification.
  - Inactive membership (`403`), cross-role rejection (`403`), and revoked session (`401`).

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**.

## 3. PostgreSQL 18.4 Parity & Security Suite (`run_parity.py --vault002`)
Command: `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'; python -u test/run_parity.py --vault002`
- **Passed (`exit code 0`, `98 passed, 4 warnings in 143.20s (0:02:23)`, 0 failed, 0 errors, 0 skipped)**.
- **Isolation Check:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 4. Playwright Desktop, Tablet & Mobile Verification (All 5 Roles)
- **Passed (`exit code 0`)**: Verified `LAB_ADMIN`, `BRANCH_ADMIN`, `RECEPTIONIST`, `TECHNICIAN`, and `PATHOLOGIST` at `375x812` (mobile), `768x1024` (tablet), and `1280x800` (desktop) (`15/15` checks: `0` horizontal overflows, `skip-link`, and `main#main-content` present).

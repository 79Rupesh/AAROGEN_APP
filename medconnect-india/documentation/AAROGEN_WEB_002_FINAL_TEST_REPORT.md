# AAROGEN — WEB-002-FINAL-VERIFY Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npm test`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`, 0 errors)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1648 modules transformed`, `dist/assets/index-Cpn9eE8m.js 405.77 kB`, `26.28s`)**
- `npm test` (`vitest run`): **Passed (`exit code 0`, `7 test files passed (7)`, `31 passed (31)`, `44.68s`)**:
  - `src/test/navigation.test.ts` (2)
  - `src/test/apiClient.test.ts` (3)
  - `src/test/phr.test.tsx` (3)
  - `src/test/portals.test.tsx` (3)
  - `src/test/web002IntegrationCrypto.test.tsx` (7)
  - `src/test/web002VerifySecurity.test.tsx` (6)
  - `src/test/web002PatientPortal.test.tsx` (7)

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**

## 3. PostgreSQL 18.4 Parity Suite (`run_parity.py --vault002`)
Command: `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'; python -u test/run_parity.py --vault002`
- **Passed (`exit code 0`, `98 passed, 4 warnings in 112.12s (0:01:52)`, 0 failed, 0 errors, 0 skipped)**
- **Alembic Lineage:** `Verified ancestry: 19 revisions. Outside lineage: ['0011_sync_model_columns']` (`0001_initial` -> `0019_numeric_health_ids` on isolated PostgreSQL 18.4 `aarogen_auth004_test`, schema `phr_sandbox`).
- **Isolation Check:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 4. Playwright Viewport & Accessibility Check
- **Passed (`exit code 0`)**: 39 route-viewport checks (`375x812`, `768x1024`, `1280x800`), 0 horizontal overflows, skip-link focus verified.

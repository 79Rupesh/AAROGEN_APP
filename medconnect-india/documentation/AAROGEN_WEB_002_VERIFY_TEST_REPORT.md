# AAROGEN — WEB-002-VERIFY Test Report

## 1. `frontend-vite` Checks (After Final Edits)
- `npm run typecheck` (`tsc --noEmit`): **Passed** (0 errors).
- `npm run lint` (`eslint .`): **Passed** (0 errors, 0 warnings).
- `npm run build` (`tsc -b && vite build`): **Passed** (`dist/` built, 1630 modules transformed).
- `npm test` (`vitest run`): **Passed — 6 test files passed, 24 tests passed**:
  - `src/test/navigation.test.ts` (2 tests)
  - `src/test/apiClient.test.ts` (3 tests)
  - `src/test/phr.test.tsx` (3 tests)
  - `src/test/portals.test.tsx` (3 tests)
  - `src/test/web002PatientPortal.test.tsx` (7 tests)
  - `src/test/web002VerifySecurity.test.tsx` (6 tests): cross-portal staff redirect, `401` session revocation, live FastAPI `PatientCardResponse`/`PatientReportListItem` + X25519 unavailable notice, `ACTIVE` vs expired-timestamp `EXPIRED` consent handling, `422` integrity failure in `SecureDocumentViewerModal`, and missing appointment slot notice + `500` catalog error handling.

## 2. Next.js `frontend/` Regression Check
- `npx tsc --noEmit` & `npm run lint`: **Passed** (`✔ No ESLint warnings or errors`).

## 3. Isolated Backend PostgreSQL Runner
- `python backend-nest/test/run_parity.py --vault002` exited with code `1` (`Install PostgreSQL server utilities and npm, or set PG_BINDIR.`) in this shell environment.

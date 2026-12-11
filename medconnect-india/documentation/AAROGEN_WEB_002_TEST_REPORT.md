# AAROGEN — WEB-002 Test Report

## 1. `frontend-vite` Checks (Executed After Final Edit)
- **`npm run typecheck` (`tsc --noEmit`)**: Passed (`exit code 0`, 0 errors).
- **`npm run lint` (`eslint .`)**: Passed (`exit code 0`, 0 errors, 0 warnings).
- **`npm run build` (`tsc -b && vite build`)**: Passed (`exit code 0`, built `dist/index.html`, `dist/assets/index-BmArn8-T.css` 21.19 kB, `dist/assets/index-C8fOcu9m.js` 354.03 kB).
- **`npm test` (`vitest run`)**: Passed (`exit code 0`, **5 test files passed, 18 tests passed**):
  - `src/test/navigation.test.ts` (2 tests)
  - `src/test/apiClient.test.ts` (3 tests)
  - `src/test/phr.test.tsx` (3 tests)
  - `src/test/portals.test.tsx` (3 tests)
  - `src/test/web002PatientPortal.test.tsx` (7 tests): Patient dashboard & zero fabricated stats, Digital Health Card & non-secret QR notice, Medical Timeline pagination/filtering, Lab Reports (`VERIFIED`/`AMENDED`/`PRELIMINARY`/`REJECTED`), Patient Document Upload (`UNVERIFIED` attribution), `SecureDocumentViewerModal` short-lived grant & `403` revoked consent handling, Consent approve/revoke, and mobile navigation drawer (`role="dialog"`).

## 2. Existing Next.js `frontend/` Regression Check
- `npx tsc --noEmit` & `npm run lint`: Passed (`exit code 0`, `✔ No ESLint warnings or errors`).

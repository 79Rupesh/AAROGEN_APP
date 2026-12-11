# AAROGEN — WEB-001 Test Report

## 1. Environment
- **Workspace:** `c:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend-vite`
- **Node / npm:** `v24.19.0` / `11.17.0`
- **Build & Test Tooling:** Vite `7.3.8`, TypeScript `5.7.3`, ESLint `9.x`, Vitest `3.2.7`, React Testing Library `16.2.0`

## 2. Commands Executed & Observed Results
1. **`npm run typecheck` (`tsc --noEmit`)**: Passed (`exit code 0`, 0 errors).
2. **`npm run lint` (`eslint .`)**: Passed (`exit code 0`, 0 errors, 0 warnings).
3. **`npm run build` (`tsc -b && vite build`)**: Passed (`exit code 0`, built `dist/index.html`, `dist/assets/index-CFQTsPOq.css` 19.22 kB, `dist/assets/index-ZwvcCUCk.js` 325.30 kB in 16.95s).
4. **`npm test` (`vitest run`)**: Passed (`exit code 0`, **4 test files passed, 11 tests passed**):
   - `src/test/apiClient.test.ts` (3 tests): `X-CSRF-Token` attachment on `POST`, single-flight `/auth/refresh` on concurrent `401` responses, and `ApiError` `403` permission classification.
   - `src/test/navigation.test.ts` (2 tests): Role-based default route resolution (`PATIENT`, `DOCTOR`, `STAFF`) and strict role-filtered Lab navigation (`RECEPTIONIST`, `PATHOLOGIST`, `BRANCH_ADMIN`).
   - `src/test/phr.test.tsx` (3 tests): `VerificationStatusBadge` (`VERIFIED`, `UNVERIFIED`, `PENDING`, `REJECTED`, `AMENDED`), `MedicalTimeline`, and `ConsentControls` approve/revoke callbacks.
   - `src/test/portals.test.tsx` (3 tests): Unauthenticated `/patient` redirect to `/login`, Patient Portal non-leakage of Lab QC/Inventory operations, and `RECEPTIONIST` `403` block on `/lab/governance`.

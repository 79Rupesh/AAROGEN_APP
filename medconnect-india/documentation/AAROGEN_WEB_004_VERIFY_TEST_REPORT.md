# AAROGEN — WEB-004-VERIFY Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npx vitest run --maxWorkers=2 --testTimeout=15000`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`, 0 errors)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1715 modules transformed`, `dist/assets/index-BxgsZFJh.js 542.99 kB`, `15.72s`)**
- `vitest run --maxWorkers=2 --testTimeout=15000`: **Passed (`exit code 0`, `Test Files 13 passed (13)`, `Tests 60 passed (60)`, `49.20s`)**, including:
  - `src/test/web004VerifySecurity.test.tsx` (3 suites): exact `results/review` (`result_ids`), `qc/runs` (`observed_value`), `ReceivePayment` (`request_id`, `amount`, `mode`), partially paid invoice void protection, and full Pathologist Ed25519 signing/release against `public_key` + raw PDF binary.
  - `src/test/web004LabPortal.test.tsx` (6 suites).

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**.

## 3. PostgreSQL 18.4 Suites
- **`run_parity.py --vault002` (`$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'`):** **Passed (`exit code 0`, `98 passed, 4 warnings in 182.23s (0:03:02)`, `Public relation/column/ACL snapshot matched before and after VAULT-002.`)**
- **`run_parity.py --branch-review`:** **Failed (`exit code 1`)** during `alembic upgrade head` (`KeyError: '0010_doctor_keys_and_reencrypted_capsules'` caused by `0011_sync_model_columns` outside the 19-revision lineage).

## 4. Playwright Desktop, Tablet & Mobile Verification
- **Passed (`exit code 0`)**: 15/15 checks across all 5 roles at `375x812`, `768x1024`, and `1280x800` (`0` horizontal overflows, `skip-link` & `main#main-content` verified).

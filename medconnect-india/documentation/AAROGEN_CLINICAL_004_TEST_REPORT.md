# AAROGEN CLINICAL-004 — Test Report

Date: 2026-12-12

## 1. Backend & Disposable PostgreSQL 18.4 Results (Post-Edit)

| Command / Suite | Exit Code | Result |
| --- | --- | --- |
| `alembic upgrade head` -> `downgrade 0025_security_001_mfa` -> `upgrade head` | `0` | Clean schema upgrade/rollback/re-upgrade (`0026_clinical_004`) |
| `pytest -v tests/test_clinical_004.py` (disposable PG 18.4) | `0` | `1 passed` (full lifecycle + concurrency + Ed25519 + RLS) |
| `python -u test/run_parity.py --auth004` (`backend-nest/`) | `0` | Python `177 passed, 32 skipped`; `auth004_clinical_diagnostic.py` `1 passed`; NestJS parity `32 passed` |
| `python -u test/run_parity.py --branch-review` (`backend-nest/`) | `0` | `6 passed` (`0026_clinical_004` head, all 5 new tables in `Forced RLS tables`) |
| `python -u test/run_parity.py --lab002` (`backend-nest/`) | `0` | `9 passed` (`0026_clinical_004` upgrade/downgrade/re-upgrade verified) |
| `python -u test/run_parity.py --vault002` (`backend-nest/`) | `0` | `98 passed`; `Public relation/column/ACL snapshot matched before and after VAULT-002.` |

## 2. Flutter & Web Frontend Results (Post-Edit)

| Command / Suite | Exit Code | Result |
| --- | --- | --- |
| `flutter analyze --no-pub` (`apps/android/`) | `0` | `No issues found!` |
| `flutter test --no-pub` (`apps/android/`) | `0` | `46 passed, 2 skipped` (`live_account_test.dart`, `live_contract_test.dart`) |
| `frontend-vite`: `npm run typecheck`, `npm run lint`, `npm run build`, `npx vitest run` | `0` | `16 passed (16)` files, `65 passed (65)` tests (includes `clinical004.test.tsx`) |
| `frontend` (Next.js): `npx tsc --noEmit` + `npm run lint` | `0` | `No ESLint warnings or errors` |
| `python -u scripts/export_clean_source.py` | `0` | `1198` files, `4.72 MB`, `ZIP testzip() integrity check: PASS` |

# AAROGEN BRANCH-003 — Test Report

All PostgreSQL tests ran on disposable PostgreSQL 18.4 instances (`PG_BINDIR = D:\Program Files\PostgreSQL\18\bin`) with restricted application role `medconnect_app_user`.

| Suite / Command | Exit Code | Counts & Output |
| --- | --- | --- |
| `alembic heads; alembic branches` | `0` | Single head `0020_branch_sandbox_schema (head)`, 0 branches |
| `python -u test/run_parity.py --branch-review` | `0` | `alembic upgrade head` through `0020_branch_sandbox_schema`; `6 passed, 5 warnings in 5.78s`; `16` forced RLS tables, `17` policies |
| `python -u test/run_parity.py --vault002` | `0` | `98 passed, 4 warnings in 144.96s`; public relation/column/ACL snapshot matched |
| Disposable `verify_branch_003_db.py` (`0020` upgrade/downgrade + `BRANCH-002` + `BRANCH-003` pytest) | `0` | Empty DB `0020` upgrade, `0020` → `0011_sync_model_columns` → `head` OK; `6 passed, 4 warnings in 7.13s` (`test_branch_003_management.py`, `test_branch_002_sandbox.py`, `test_branch_002_verify_workflows.py`, `test_branch_002_verify_rls_concurrency.py`) |
| `frontend-vite`: `npm run typecheck`, `npm run lint`, `npm run build` | `0` | `tsc --noEmit`, `eslint .`, `vite build` (`1716` modules) passed |
| `frontend-vite`: `npx vitest run --no-file-parallelism` | `0` | `14 passed (14)` test files, `62 passed (62)` tests (including `BranchDirectoryCard.test.tsx` `2/2`) |
| `frontend/` Next.js: `npx tsc --noEmit`, `npm run lint` | `0` | `0` TypeScript errors, `No ESLint warnings or errors` |
| `python -u test/run_parity.py --auth004` (earlier run before `@example.com` fix) | `1` | Nest parity `32/32` passed; Python suite `159 passed, 31 skipped, 1 error` (before `@example.com` fix); unrelated `auth004_clinical_diagnostic.py::test_critical_alert_acknowledgement_preserves_structured_reference` failed (`assert False`) |

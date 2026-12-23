# AAROGEN — PROVIDER-CLOSURE-001 Test Report

**Database Head:** `0034_core_integrity_0034` (disposable PostgreSQL 18.4)  
**Executed Suites (all exit code `0`):**
- `python -u backend-nest/test/run_parity.py --backend-integration`: **68 passed, 1 skipped** (`tests/integration_redis.py:105: No local redis-server binary`), includes `tests/test_provider_closure_001.py`, `tests/test_core_integrity_0034.py`, `tests/test_core_closure_001_fix.py`, `tests/test_tls_edge`
- `python -u backend-nest/test/run_parity.py --lab002`: **10 passed**
- `python -u backend-nest/test/run_parity.py --auth004`: **211 passed, 46 skipped** (Python), **1 passed** (clinical diagnostic), **32 passed** (NestJS parity)
- `python -u backend-nest/test/run_parity.py --vault002`: **98 passed**
- `python -u backend/tests/run_admin001_chromium.py`: `CHROMIUM_ADMIN001_E2E_PASS`, `CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS`, `CHROMIUM_ADMIN001_RESTORE_PASS`
- `python -u backend/tests/run_production001_workload_and_e2e.py`: `CROSS_PLATFORM_FINANCE_E2E=PASS`, `METRICS_ENDPOINT=PASS`, `BACKUP_RESTORE=PASS` (`backup_s=0.31 restore_s=1.74 ledger=6 refunds=1 audits=12 unbalanced=0 resolved_settle=1`)
- `apps/android`: `flutter analyze` (`No issues found!`), `flutter test` (**85 passed, 2 skipped**, includes `test/fcm_lifecycle_test.dart`)
- `frontend-vite`: `npx tsc --noEmit`, `npm run lint` (`0` errors, `2` warnings), `npx vitest run --no-file-parallelism` (**69 passed**, 17 files), `npm run build` PASS
- `apps/desktop`: `npx vitest run` (**5 passed**), `npm run build`, `cargo test --offline` (**10 passed**), `cargo clippy --offline -- -D warnings` PASS
- `lab-gateway`: `python -m pytest -q -p no:cacheprovider` (**6 passed**)
- `ruff check --no-cache --select S backend\app lab-gateway\aarogen_gateway`: **All checks passed**
- `python scripts/staging_preflight.py --allow-testing` (`ENVIRONMENT=testing`): `PREFLIGHT_OK: single_alembic_head=0034_core_integrity_0034 environment=testing yaml_strict=PASS`
- `python scripts/test_export_clean_source.py`: **3 passed**

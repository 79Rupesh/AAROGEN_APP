# AAROGEN — STAGING-001 Test Report

**Migration Head:** `0034_core_integrity_0034` · **Host:** Windows 11, 7.65 GiB RAM, PostgreSQL 18.4, Nginx 1.30.9

## Executed Commands & Observed Results (Exit Code `0`)
- `python -u backend/tests/run_staging001_acceptance.py`: `STAGING_001_WORKFLOW_PASS`, `STAGING_001_SECURITY_PASS`, `STAGING_001_BENCH n=30 errs=0 p50_ms=4.73 p95_ms=12.89`, `STAGING_001_RECOVERY_PASS`, `STAGING_001_BACKUP_RESTORE_PASS backup_s=0.38 restore_s=1.93 ledger=4 unbalanced=0`
- `python scripts/staging_preflight.py --allow-testing` (`ENVIRONMENT=testing`): `PREFLIGHT_OK: single_alembic_head=0034_core_integrity_0034 environment=testing yaml_strict=PASS`
- `ruff check --no-cache --select S backend\app lab-gateway\aarogen_gateway`: `All checks passed!`
- `npm --prefix frontend-vite audit --omit=dev`: `found 0 vulnerabilities`
- `npm --prefix frontend audit --omit=dev`: `found 0 vulnerabilities`
- `npm --prefix apps\desktop audit --omit=dev`: `found 0 vulnerabilities`
- `python scripts/test_export_clean_source.py`: `Ran 3 tests ... OK`

## Prior Verified Baselines (Unchanged Application Code Since PROVIDER-CLOSURE-001)
- `run_parity.py --backend-integration`: `68 passed, 1 skipped` (`redis-server` unavailable)
- `run_parity.py --lab002`: `10 passed`
- `run_parity.py --auth004`: `211 passed, 46 skipped` (Python), `1 passed` (clinical diagnostic), `32 passed` (NestJS parity)
- `run_parity.py --vault002`: `98 passed`
- `run_admin001_chromium.py`: `CHROMIUM_ADMIN001_E2E_PASS`, `CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS`
- `apps/android`: `flutter analyze` `0` issues, `flutter test` `85 passed, 2 skipped` (`0.10.5+17`)
- `frontend-vite`: `tsc --noEmit`, `eslint`, `69 passed`, `vite build`
- `apps/desktop`: `5` Vitest, `npm run build`, `10` Rust, `cargo clippy --offline -- -D warnings` (`0.4.6`)
- `lab-gateway`: `6 passed`

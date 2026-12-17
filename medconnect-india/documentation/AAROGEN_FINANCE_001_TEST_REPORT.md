# AAROGEN FINANCE-001 TEST REPORT

Date: 2026-12-15 · Database: Disposable PostgreSQL 18.4 (`D:\AarogenDev\hp-local\storage-001\test-databases`) · Production: **BLOCKED**

| Suite / Command | Result | Notes |
| --- | --- | --- |
| `python -u backend-nest/test/run_parity.py --backend-integration` | **47 passed, 1 skipped** (exit `0`, `31.19s`) | Includes `0030_finance_001` migration, `test_finance_001.py` (2/2), `test_provider_001.py` (5/5), `test_provider_readiness.py` (15/15), `test_backend_integration_001.py` (5/5), `integration_fix.py` (Nginx 1.30.9 HTTPS), `integration_redis.py` (1 skipped: no `redis-server` binary). |
| `python -u backend-nest/test/run_parity.py --auth004` | **203 passed, 33 skipped** (Python) + **1 passed** (diagnostic) + **32 passed** (NestJS parity), exit `0` | Schema-gated `test_finance_e2e_*` skipped on `0019_numeric_health_ids`. |
| `frontend-vite`: `typecheck`, `lint`, `test`, `build` | **66 passed** (16 files, exit `0`, `vite build` `5.74s`) | Includes updated `endpoints.finance` contracts. |
| `ruff.exe check --no-cache --select S` (`finance*.py`, `0030_finance_001.py`) | **All checks passed** (exit `0`) | Zero security lint issues. |
| Prior unchanged suites (`PROVIDER-001` baseline) | `--vault002` `98 passed`, `ANDROID006` `10 passed`, `CLINICAL004` `1 passed`, `CLINICAL005` `3 passed`, `GATEWAY002` `3 passed`, `lab-gateway` `6 passed`, `Next.js` lint/tsc pass, `apps/desktop` `8 Rust + Clippy + 5 Vitest`, `apps/android` `flutter analyze` 0 issues + `81 passed / 2 skipped` | No Android, Desktop, Gateway, or Vault source files changed in `FINANCE-001`. |
| Live payment merchant / Docker / WSL / Redis | **BLOCKED** | No live merchant keys, no `redis-server`, WSL/Docker UAC previously canceled. |

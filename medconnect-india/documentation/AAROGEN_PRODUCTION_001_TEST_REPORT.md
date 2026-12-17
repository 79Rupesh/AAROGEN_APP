# AAROGEN — PRODUCTION-001 Test Report

**Date:** 2026-12-16
**Verdict:** **VERIFIED WITH LIMITATIONS**

| Suite / Check | Command | Observed Result |
|---|---|---|
| Preflight Gate | `python scripts\staging_preflight.py --allow-testing` | `PREFLIGHT_OK: single_alembic_head=0031_admin_001`, exit `0` |
| Cross-Platform Finance E2E, Benchmark & Backup/Restore | `python -u backend\tests\run_production001_workload_and_e2e.py` | `CROSS_PLATFORM_FINANCE_E2E=PASS`, `METRICS_ENDPOINT=PASS`, `BACKUP_RESTORE=PASS` (`backup_s=0.41`, `restore_s=1.52`), exit `0` |
| Backend Integration + Local Nginx HTTPS | `python -u backend-nest\test\run_parity.py --backend-integration` | `48 passed, 1 skipped` (`redis-server`), `test_tls_edge` **PASS**, exit `0` |
| LAB-002 Complete Suite | `python -u backend-nest\test\run_parity.py --lab002` | `10 passed`, exit `0` |
| AUTH-004 + NestJS Parity | `python -u backend-nest\test\run_parity.py --auth004` | Python (`203 passed, 34 skipped`: pre-0020/0030 schema skips on 0019 disposable DB + Redis), Clinical diagnostic (`1 passed`), NestJS parity (`32 passed, 0 failed`), exit `0` |
| VAULT-002 PHR/Vault | `python -u backend-nest\test\run_parity.py --vault002` | `98 passed`, exit `0` |
| Chromium Admin & Billing E2E | `python -u backend\tests\run_admin001_chromium.py` | `CHROMIUM_ADMIN001_E2E_PASS`, exit `0` |
| Web Frontend (`frontend-vite`) | `typecheck`, `lint`, `vitest`, `vite build`, `npm audit --omit=dev` | `69 passed` (`17` files), `0` npm prod vulns, exit `0` |
| Web Frontend (`frontend` Next.js) | `next lint`, `tsc --noEmit`, `npm audit --omit=dev` | `No ESLint warnings or errors`, `0` npm prod vulns, exit `0` |
| Windows Desktop (`apps/desktop`, `0.4.1`) | `typecheck`, `vitest`, `cargo test --offline`, `cargo clippy --offline -- -D warnings`, `npm audit --omit=dev` | `5 passed` Vitest; `9 passed` Rust; Clippy exit `0`; `0` npm prod vulns |
| Android (`apps/android`, `0.10.1+13`) | `flutter analyze --no-pub`, `flutter test --no-pub --concurrency=1`, `Medium_Phone_API_37.0` install/launch | `0` issues; `82 passed, 2 skipped` (`live_account_test`, `live_contract_test` opt-in runners); `APP_PID=2477` (`EMULATOR_0_10_1_PASS`) |
| Laboratory Gateway | `pytest -q` (`lab-gateway`) | `6 passed`, exit `0` |
| Ruff Runtime SAST | `ruff.exe check --no-cache --select S backend\app lab-gateway\aarogen_gateway` | `All checks passed!` (`0` errors), exit `0` |
| Clean Export Hygiene | `pytest -q scripts\test_export_clean_source.py` | `3 passed, 73 subtests passed`, exit `0` |

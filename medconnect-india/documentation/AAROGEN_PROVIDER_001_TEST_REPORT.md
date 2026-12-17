# AAROGEN PROVIDER-001 TEST REPORT

Date: 2026-12-15 · Database: Disposable PostgreSQL 18.4 (`D:\AarogenDev\hp-local\storage-001\test-databases`) · Production: **BLOCKED**

| Suite / Command | Result | Notes |
| --- | --- | --- |
| `python -u backend-nest/test/run_parity.py --backend-integration` | **45 passed, 1 skipped** (exit `0`, `78.82s`) | Includes `test_provider_001.py`, `test_provider_readiness.py`, `test_backend_integration_001.py`, `integration_fix.py` (Nginx 1.30.9 HTTPS), `integration_redis.py` (1 skipped: no `redis-server` binary), `test_health.py`, `test_multitenant_rls.py`, `test_security_001_hardening.py`, `test_security_001_fix.py`. |
| `ruff.exe check --no-cache --select S` (provider & config files) | **All checks passed** (exit `0`) | Zero security lint issues. |
| `python -u backend-nest/test/run_parity.py --auth004` | **202 passed, 32 skipped** (Python) + **1 passed** (diagnostic) + **32 passed** (NestJS parity), exit `0` | Disposable PostgreSQL 18.4 (`0019_numeric_health_ids`). |
| `python -u backend-nest/test/run_parity.py --vault002` | **98 passed, 0 failed** (exit `0`, `159.96s`) | Public relation/column/ACL snapshot matched before and after. |
| `AAROGEN_ANDROID006_ONLY=1 python -u backend-nest/test/run_parity.py --lab002` | **10 passed, 0 failed** (exit `0`, `13.84s`) | Notification worker outbox & lease reclaim. |
| `AAROGEN_CLINICAL004_ONLY=1 python -u backend-nest/test/run_parity.py --lab002` | **1 passed, 0 failed** (exit `0`, `1.59s`) | Clinical consultations & prescriptions. |
| `AAROGEN_CLINICAL005_ONLY=1 python -u backend-nest/test/run_parity.py --lab002` | **3 passed, 0 failed** (exit `0`, `13.44s`) | V1/V2 correction & print authorization. |
| `AAROGEN_GATEWAY002_ONLY=1 python -u backend-nest/test/run_parity.py --lab002` | **3 passed, 0 failed** (exit `0`, `9.05s`) | Gateway ingestion & quarantine. |
| `lab-gateway`: `pytest tests/test_gateway002.py` | **6 passed, 0 failed** (exit `0`, `0.50s`) | Local SQLite buffer & key scope. |
| `scripts/test_export_clean_source.py` | **3 passed, 73 subtests passed** (exit `0`, `0.25s`) | Export exclusion hygiene verified. |
| `frontend-vite`: `typecheck`, `lint`, `test`, `build` | **66 passed** (16 files, exit `0`) | `tsc --noEmit`, `eslint`, `vitest`, `vite build` clean. |
| `frontend` (Next.js): `npm run lint`, `npx tsc --noEmit` | **Passed** (exit `0`) | Zero ESLint warnings or errors. |
| `apps/desktop`: `cargo test --offline --locked`, `cargo clippy -- -D warnings`, `npm test` | **8 Rust passed**, Clippy clean, **5 Vitest passed** (exit `0`) | Compiled into `D:\AarogenDev\hp-local\storage-001\desktop-target`. |
| `apps/android`: `flutter analyze --no-pub`, `flutter test --no-pub --concurrency=1` | **0 analyzer issues**, **81 passed, 2 skipped** (exit `0`) | Live-only emulator tests skipped without emulator flag. |
| Live external providers / Docker / WSL / Redis | **BLOCKED** | No live credentials, no `redis-server`, WSL/Docker UAC previously canceled. |

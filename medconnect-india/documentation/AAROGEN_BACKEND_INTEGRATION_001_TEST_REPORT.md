# AAROGEN BACKEND-INTEGRATION-001 TEST REPORT

Date: 2026-12-13 · Database: Disposable PostgreSQL 18.4 (`PG_BINDIR=D:\Program Files\PostgreSQL\18\bin`) · Production Status: **BLOCKED**

| Suite / Command | Result | Notes |
| --- | --- | --- |
| `python -u backend-nest/test/run_parity.py --backend-integration` | **19 passed, 0 failed** (exit 0) | `alembic upgrade head` (`0001`..`0029_gateway_002`), OpenAPI sandbox exclusion, `/api/v1/health` + `/api/v1/ready`, `X-Request-ID` correlation, Redis fail-closed & PG fallback, `FORCE ROW LEVEL SECURITY` + pool-reuse isolation, `pg_dump` + `psql` backup/restore, `test_health.py`, `test_multitenant_rls.py`, `test_security_001_hardening.py`, `test_security_001_fix.py`. |
| `python -u backend-nest/test/run_parity.py --auth004` | **182 passed, 32 skipped** (Python) + **1 passed** (clinical diagnostic) + **32 passed** (NestJS parity), exit 0 | Verified against disposable PostgreSQL 18.4 (`0019_numeric_health_ids`) and `aarogen_auth_reader`. |
| `python -u backend-nest/test/run_parity.py --vault002` | **98 passed, 0 failed** (exit 0) | Public relation/column/ACL snapshot matched before and after PHR/VAULT rehearsal. |
| `python -u backend-nest/test/run_parity.py --lab002` | **9 passed, 1 failed** (exit 1) | 9 API/DB/workflow tests passed; `test_chromium_booking_to_signed_report` timed out (`30000ms`) navigating to `http://127.0.0.1:50186/login`. |
| `frontend-vite`: `npm run typecheck`, `npm test -- --run`, `npm run build` | **66 passed** (16 files), build exit 0 | `tsc --noEmit` and `vite build` succeeded cleanly. |
| `apps/android`: `flutter analyze`, `flutter test` | **0 analyzer issues**, **81 passed, 2 skipped** (exit 0) | Live-only emulator tests skipped without emulator flag. |
| `apps/desktop`: `cargo test --offline --manifest-path src-tauri/Cargo.toml` + `npm test -- --run` | **7 Rust passed**, **5 Vitest passed** (exit 0) | `CARGO_HOME=D:\AarogenDev\cargo-cache`, `CARGO_TARGET_DIR=D:\AarogenDev\desktop-target`. |
| `lab-gateway`: `python -m pytest tests/test_gateway002.py` | **6 passed, 0 failed** (exit 0) | Local SQLite queue, corruption/rollback, and key scope verified. |
| `scripts/test_export_clean_source.py` | **3 passed, 64 subtests passed** (exit 0) | Export hygiene rules verified. |
| Docker / Nginx live container smoke | **NOT EXECUTED** | `docker` and `nginx` binaries are not installed on this Windows host. |

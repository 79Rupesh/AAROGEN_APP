# AAROGEN — SECURITY-002 Test Report

**Date:** 2026-12-15
**Verdict:** **VERIFIED WITH LIMITATIONS**

| Suite | Command / Runner | Result |
|---|---|---|
| Backend Integration | `python -u backend-nest\test\run_parity.py --backend-integration` | `47 passed, 2 skipped` (`Nginx`, `redis-server`), exit `0` |
| AUTH-004 + NestJS Parity | `python -u backend-nest\test\run_parity.py --auth004` | Python `203 passed, 34 skipped`; Clinical diagnostic `1 passed`; NestJS parity `32 passed, 0 failed`, exit `0` |
| VAULT-002 PHR/Vault | `python -u backend-nest\test\run_parity.py --vault002` | `98 passed`, exit `0` |
| Chromium Admin & Billing E2E | `python -u backend\tests\run_admin001_chromium.py` | `CHROMIUM_ADMIN001_E2E_PASS`, exit `0` |
| Lab Gateway | `pytest -q` (`lab-gateway`) | `6 passed`, exit `0` |
| Web Frontend (`frontend-vite`) | `typecheck`, `lint`, `vitest`, `vite build` | `69 passed` (`17` files), all exit `0` |
| Web Frontend (`frontend`) | `next lint`, `tsc --noEmit` | `No ESLint warnings or errors`, exit `0` |
| Android (`apps/android`) | `flutter analyze`, `flutter test` | `No issues found!`; `82 passed, 2 skipped`, exit `0` |
| Desktop (`apps/desktop`) | `typecheck`, `vitest`, `cargo test --offline`, `cargo clippy --offline -- -D warnings` | `5 passed` Vitest; `9 passed` Rust; clippy exit `0` |
| Clean Export Hygiene | `pytest -q scripts\test_export_clean_source.py` | `3 passed, 73 subtests passed`, exit `0` |

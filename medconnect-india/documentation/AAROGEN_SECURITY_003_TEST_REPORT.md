# AAROGEN — SECURITY-003 Test Report

**Date:** 2026-12-16
**Verdict:** **VERIFIED WITH LIMITATIONS**

| Suite | Command / Runner | Result |
|---|---|---|
| Backend Integration + Local Nginx HTTPS | `python -u backend-nest\test\run_parity.py --backend-integration` (`BIFIX_NGINX=D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe`) | `48 passed, 1 skipped` (`redis-server`), `test_tls_edge` **PASS**, exit `0` |
| LAB-002 Complete Suite | `python -u backend-nest\test\run_parity.py --lab002` | `10 passed`, exit `0` |
| AUTH-004 + NestJS Parity | `python -u backend-nest\test\run_parity.py --auth004` | Python `203 passed, 34 skipped`; Clinical diagnostic `1 passed`; NestJS parity `32 passed, 0 failed`, exit `0` |
| VAULT-002 PHR/Vault | `python -u backend-nest\test\run_parity.py --vault002` | `98 passed`, exit `0` |
| Chromium Admin & Billing E2E | `python -u backend\tests\run_admin001_chromium.py` | `CHROMIUM_ADMIN001_E2E_PASS`, exit `0` |
| Web Frontend (`frontend-vite`) | `npm audit --omit=dev`, `typecheck`, `lint`, `vitest`, `vite build` | `0` prod vulns; `69 passed` (`17` files), exit `0` |
| Web Frontend (`frontend` Next.js) | `npm audit --omit=dev`, `next lint`, `tsc --noEmit` | `0` prod vulns; `No ESLint warnings or errors`, exit `0` |
| Windows Desktop (`apps/desktop`) | `npm audit --omit=dev`, `vitest`, `cargo test --offline`, `cargo clippy --offline -- -D warnings` | `0` prod vulns; `5 passed` Vitest; `9 passed` Rust; Clippy exit `0` |
| Android (`apps/android`) | `flutter analyze --no-pub`, `flutter test --no-pub --concurrency=1`, `Medium_Phone_API_37.0` launch | `0` analyzer issues; `82 passed, 2 skipped`; APK installed & launched (`APP_PID=2469`) |
| Laboratory Gateway | `pytest -q` (`lab-gateway`) | `6 passed`, exit `0` |
| Ruff Security SAST (Runtime) | `ruff.exe check --no-cache --select S backend\app lab-gateway\aarogen_gateway` | `All checks passed!` (`0` errors), exit `0` |
| Secret Scan | Local regex scan across `5,255` source/config files | `0` hits (`SECRET_SCAN_HITS: 0`) |
| Clean Export Hygiene | `pytest -q scripts\test_export_clean_source.py` | `3 passed, 73 subtests passed`, exit `0` |

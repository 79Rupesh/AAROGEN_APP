# AAROGEN — CLINICAL-ACCEPTANCE-001 Test Report

**Date:** 21 December 2026 · **Migration Head:** `0037_clinical_acceptance` · **Android:** `0.10.5+17` · **Windows:** `0.4.7`  
All checks executed sequentially on disposable PostgreSQL 18.4 (`TEST ONLY` synthetic fixtures).

| Command / Suite | Exit Code | Observed Result | Notes / Skips |
|---|---|---|---|
| `ENVIRONMENT=testing python scripts\staging_preflight.py --allow-testing` | `0` | `PREFLIGHT_OK: single_alembic_head=0037_clinical_acceptance environment=testing yaml_strict=PASS` | Single head & strict YAML validated |
| `python scripts\clinical_inventory.py` | `0` | `371 route declarations` | Generated `AAROGEN_CLINICAL_OPERATIONS.csv` |
| `ruff check --no-cache --select S backend\app lab-gateway\aarogen_gateway` | `0` | `All checks passed!` | `0` security lint errors |
| `Push-Location frontend; npx tsc --noEmit` & `npm --prefix frontend run lint` | `0` | Next.js `tsc` + ESLint `No ESLint warnings or errors` | Web Next.js portal |
| `Push-Location frontend-vite; npx tsc --noEmit; npm run lint; npm test -- --run; npm run build` | `0` | `0` lint errors (`2` hook warnings), `17` files / `69 passed`, Vite production bundle built | Web React/Vite portal |
| `Push-Location apps\desktop; npm test; npm run build` & `cargo test --offline` & `cargo clippy --offline -- -D warnings` | `0` | `5 passed` (Vitest), build OK, `10 passed` (Rust `lib.rs`), `0` Clippy warnings | Windows Tauri `0.4.7` |
| `Push-Location lab-gateway; python -m pytest -p no:cacheprovider tests -q` | `0` | `14 passed` | Synthetic gateway profiles & delivery |
| `python -u backend-nest\test\run_parity.py --lab002` | `0` | `10 passed` (includes `clinical_acceptance001.verify_authorities`, Chromium clinical E2E, `integration_restore.rehearse` w/ `clinical_links`, `desktop001`, `gateway002`) | Upgraded `0020` -> `0023` -> `0037` preserving prior fixtures |
| `python -u backend-nest\test\run_parity.py --vault002` | `0` | `98 passed` | Encrypted PHR/VAULT isolation & ACL snapshot match |
| `python -u backend-nest\test\run_parity.py --auth004` | `0` | `215 passed, 46 skipped` (Python), `1 passed` (clinical diag), `32 passed` (NestJS parity) | Existing 46 skips for optional/Redis fixtures |
| `python -u backend-nest\test\run_parity.py --backend-integration` | `0` | `68 passed, 1 skipped` | Skipped: `integration_redis.py:105` (no local `redis-server` binary); `test_tls_edge` Nginx `1.30.9` PASS |
| `python backend\tests\run_staging001_acceptance.py` | `0` | `STAGING_001_WORKFLOW_PASS`, `SECURITY_PASS`, `BENCH n=30 errs=0 p50=2.89ms p95=3.35ms`, `RECOVERY_PASS`, `BACKUP_RESTORE_PASS backup_s=0.34 restore_s=1.50 ledger=4 unbalanced=0` | Live Uvicorn + `pg_dump`/`pg_restore` |
| `python backend\tests\run_admin001_chromium.py` | `0` | `CHROMIUM_ADMIN001_E2E_PASS`, `CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS`, `CHROMIUM_ADMIN001_RESTORE_PASS` | Admin portal & privacy governance E2E |
| `python -m pytest -p no:cacheprovider backend\tests\test_security_004.py backend\tests\test_security_001_hardening.py -q` | `0` | `8 passed` | JWT claims, `DEBUG` guard, MFA/login sanitization |
| `AAROGEN_CLINICAL004_ONLY=1 python -u backend-nest\test\run_parity.py --lab002` | `0` | `1 passed` | Doctor consultation & signed Rx PDF/QR lifecycle |
| `AAROGEN_CLINICAL005_ONLY=1 python -u backend-nest\test\run_parity.py --lab002` | `0` | `3 passed` | Correction V1/V2 & withdrawal workflow |
| `AAROGEN_GATEWAY002_ONLY=1 python -u backend-nest\test\run_parity.py --lab002` | `0` | `9 passed` | Includes `alembic downgrade 0028_android_006` -> `upgrade head` (`0037`) |
| `AAROGEN_ANDROID006_ONLY=1 python -u backend-nest\test\run_parity.py --lab002` | `0` | `11 passed` | Notification inbox & leased delivery worker |
| `flutter analyze --no-pub` & `flutter test --no-pub` (`apps/android/`) | `0` | `0` analyzer issues; `85 passed, 2 skipped` | Android `0.10.5+17` |
| `python scripts\test_export_clean_source.py` | `0` | `3 passed` | Clean ZIP secret/db/key exclusion check |
| Not Executed / External Blockers | N/A | Live `redis-server`, Docker Engine, physical medical analyzers/scanners/printers, physical Android phone, live external NMC/ABDM/Twilio/SMTP/S3/KMS providers, third-party pen test, human legal/clinical sign-off | Accurately kept **BLOCKED / NOT EXECUTED** |

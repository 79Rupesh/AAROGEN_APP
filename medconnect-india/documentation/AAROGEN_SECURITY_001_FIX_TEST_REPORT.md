# AAROGEN — SECURITY-001-FIX Test Report

Date: 2026-12-12  
PostgreSQL Test Engine: PostgreSQL 18.4 (`D:\Program Files\PostgreSQL\18\bin`)

## 1. Backend & Database Regression Results (Post-Edit)

| Suite / Command | Exit Code | Results |
| --- | --- | --- |
| `python -u test/run_parity.py --auth004` (`backend-nest/`) | `0` | NestJS parity `32 passed`; Python suite `176 passed, 32 skipped`; `auth004_clinical_diagnostic.py` `1 passed` |
| `python -u test/run_parity.py --branch-review` (`backend-nest/`) | `0` | `0025_security_001_mfa` head verified; `6 passed` |
| `python -u test/run_parity.py --lab002` (`backend-nest/`) | `0` | `0025_security_001_mfa` upgrade/downgrade/re-upgrade verified; `8 passed` |
| `python -u test/run_parity.py --vault002` (`backend-nest/`) | `0` | `98 passed, 4 warnings`; `Public relation/column/ACL snapshot matched before and after VAULT-002.` |
| `verify_mfa_0025.py` (disposable PG 18.4) | `0` | `4 passed` + `Backup & restore + post-restore RLS verification: PASS` |
| `test_security_001_fix.py::test_redis_distributed_rate_limiter_atomic_and_fail_closed` | `0` | `1 passed` |

## 2. Android Security & Build Results (Post-Edit)

| Check / Command | Exit Code | Results |
| --- | --- | --- |
| `flutter analyze --no-pub` | `0` | `No issues found!` |
| `flutter test --no-pub test/security_001_fix_pinning_test.dart` | `0` | `All tests passed!` (live local OpenSSL HTTPS server: primary/backup pin pass, wrong pin fail, untrusted cert fail, wrong host fail) |
| `flutter test --no-pub` | `0` | `32 passed, 2 skipped, 0 failed` (2 opt-in live server tests skipped) |
| `apps/android/build/verified/AAROGEN-SECURITY-001-FIX-debug.apk` | `0` | `213,732,157` bytes, SHA-256 `9b8ee1f2cb709c1e4426c0db3a42e9cd6af71b7073277fc458b3e4eda2e7006e`, `apksigner` `CN=Android Debug, O=Android, C=US` (`a2307ae3a3574d5adf8588357ce2f5d83d8a5cabd1da1ea0f248331c49630e05`) |
| Emulator install/launch (`AAROGEN-SECURITY-001-FIX-debug.apk`) | N/A | **NOT EXECUTED** in this session |
| Physical-device acceptance | N/A | **NOT EXECUTED** (no physical device connected) |

## 3. Web Frontend Regression Results (Post-Edit)

| Check / Command | Exit Code | Results |
| --- | --- | --- |
| `frontend-vite`: `npm run typecheck` | `0` | Pass |
| `frontend-vite`: `npm run lint` | `0` | Pass |
| `frontend-vite`: `npm run build` | `0` | Pass (`1723` modules) |
| `frontend-vite`: `npx vitest run --no-file-parallelism --testTimeout=30000` | `0` | `15 passed (15)` test files, `63 passed (63)` tests |
| `frontend`: `npx tsc --noEmit` + `npm run lint` | `0` | Pass (`No ESLint warnings or errors`) |

## 4. Export Hygiene & Supply-Chain Scanners

| Check / Command | Exit Code | Results |
| --- | --- | --- |
| `python -u scripts/export_clean_source.py` | `0` | `1146` files (`1146` central-directory entries), `4.61 MB`, `ZIP testzip() integrity check: PASS` |
| `bandit`, `pip-audit`, `semgrep`, `gitleaks`, `trivy`, `OWASP ZAP`, `MobSF` | N/A | **NOT EXECUTED** locally (configured in `.github/workflows/security.yml` for CI) |

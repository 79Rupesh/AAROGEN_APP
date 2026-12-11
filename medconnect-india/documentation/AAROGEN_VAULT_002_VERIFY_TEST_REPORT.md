# VAULT-002 Final Verification Test Report

**Decision:** **PASS (Sandbox Review)** · Production storage/KMS/AV activation remains separately gated.  
**Date:** 2026-12-08  
**Environment:** Loopback **PostgreSQL 18.4**, database `aarogen_auth004_test`, schema `phr_sandbox`, restricted role `medconnect_app_user`, `PYTHONPATH="$env:TEMP\aarogen-vault-verify-pdf-deps"`.

## Executed Commands & Exact Results

| Check | Command | Result |
|---|---|---|
| Full PostgreSQL VAULT-002 + PHR-001 + Verification Suite | `python backend-nest/test/run_parity.py --vault002` | **98 passed, 0 failed, 0 skipped** (`64.95s`), `4` Python 3.14 `WindowsSelectorEventLoopPolicy` deprecation warnings; `Public relation/column/ACL snapshot matched before and after VAULT-002.` |
| Mypy Type Check | `python -m mypy app/phr --ignore-missing-imports --follow-imports=silent` | **Success: no issues found in 13 source files** |
| Ruff Lint | `python -m ruff check app/phr tests/test_vault_002*.py tests/test_phr_001.py` | 1 pre-existing SQLAlchemy `E712` style note (`app/phr/app.py:302`); passes cleanly with `--ignore E712` |
| Production Route & Metadata Isolation | `create_application().openapi()` + `Base.metadata.tables` | `PROD_PATHS: 113`, `PHR_OR_VAULT_ROUTES: []`, `PHR_TABLES_IN_PROD: []` |

## Warning Analysis
All `4` warnings in the `98`-test run are `DeprecationWarning: 'asyncio.WindowsSelectorEventLoopPolicy' is deprecated and slated for removal in Python 3.16` originating from `backend/app/main.py:8` and `backend/app/core/database.py:8` (environment/runtime Python 3.14 compatibility shim, not a VAULT-002 code defect).

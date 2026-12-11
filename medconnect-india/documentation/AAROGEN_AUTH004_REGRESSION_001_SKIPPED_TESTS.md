# AAROGEN AUTH004-REGRESSION-001 — Skipped Tests Audit (31 Skipped in `--auth004`)

In `run_parity.py --auth004`, `pytest tests` executes all test modules in `backend/tests/` against the `aarogen_auth004_test` database **without** `VAULT_TEST_ADMIN_URL` or `RLS_TEST_DATABASE_URL` set. All `31` skips are intentional environment-isolation guards:

1. **`test_multitenant_rls.py` (`2` tests guarded by `restricted_app_engine` when `RLS_TEST_DATABASE_URL` is unset and `127.0.0.1:5433` is offline; `1`–`2` skipped depending on local port `5433`):**
   - `test_direct_database_queries_through_restricted_role_respect_rls`
   - `test_connection_and_transaction_reuse_does_not_leak_tenant_context`
   - **Why skipped in `--auth004`:** Requires `RLS_TEST_DATABASE_URL` pointing to a restricted `medconnect_app_user` DB; executed when `RLS_TEST_DATABASE_URL` is provided (or via `run_parity.py --branch-review`).
2. **`test_phr_001.py` & `test_vault_002_*.py` (`30` tests guarded by `vault_fixtures.disposable_urls()` when `VAULT_TEST_ADMIN_URL` is unset):**
   - `test_phr_001.py`: `test_phr_001_end_to_end_identity_storage_consent_versioning_and_rls` (`1`)
   - `test_vault_002_api.py`: `12` tests (including parametrized `test_scan_retry_and_quarantine` and `test_faults_release_no_document`)
   - `test_vault_002_verify_antivirus.py`: `2` DB-backed tests (`test_file_structure_extension_and_empty_input`, `test_duplicate_rescan_reads_one_final_verdict`)
   - `test_vault_002_verify_authorization.py`: `4` tests
   - `test_vault_002_verify_concurrency.py`: `2`+ parametrized tests
   - `test_vault_002_verify_failures.py`: `test_prepublication_key_and_storage_outages` (`1`)
   - `test_vault_002_verify_rls.py`: `2` tests
   - **Why skipped in `--auth004`:** Intentionally reserved for `run_parity.py --vault002` (which initializes `phr_sandbox` / `vault_sandbox` and sets `VAULT_TEST_ADMIN_URL`, running all `98` PHR/VAULT tests).

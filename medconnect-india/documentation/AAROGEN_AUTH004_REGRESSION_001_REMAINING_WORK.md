# AAROGEN AUTH004-REGRESSION-001 — Remaining Work

1. **Production Deployment & Migrations:** `0020_branch_sandbox_schema` and `phr_sandbox` / `vault_sandbox` remain sandbox-only; production activation requires separate security review and backup/restore rehearsal.
2. **Optional `--auth004` Runner Enhancement:** `run_parity.py --auth004` currently omits `RLS_TEST_DATABASE_URL`, causing `test_multitenant_rls.py`'s restricted-role check to skip during `--auth004` (it runs in `--branch-review`).

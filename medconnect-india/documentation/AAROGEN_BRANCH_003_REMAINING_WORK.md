# AAROGEN BRANCH-003 — Remaining Work & Blockers

1. **Production Route Activation (D8):** `/sandbox/laboratories/...` routes remain isolated in `create_branch_sandbox_app()` and are not mounted in `backend/app/api/v1/router.py`; production cutover requires separate approval.
2. **Production Migration Rollout:** `0020_branch_sandbox_schema` has only been tested on disposable PostgreSQL 18.4 databases; production rollout requires a maintenance window and `pg_dump` backup/restore rehearsal.
3. **Full Auth004 `auth004_clinical_diagnostic.py`:** Unrelated existing `test_critical_alert_acknowledgement_preserves_structured_reference` failed in `run_parity.py --auth004` (`assert observed[str(candidate)]`).
4. **Interactive Frontend Branch Mutations:** `frontend-vite/` currently integrates branch directory display (`<BranchDirectoryCard />`) with graceful sandbox-boundary fallback; full interactive branch creation/activation/handoff forms depend on approved production route mounting.

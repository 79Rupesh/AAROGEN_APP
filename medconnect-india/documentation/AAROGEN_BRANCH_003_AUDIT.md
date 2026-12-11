# AAROGEN BRANCH-003 — Initial Repository Audit

## Inspected Modules & Documentation

- `backend/app/branch_sandbox/app.py`, `models.py`, `policy.py`, `integration.py`, `auth004.sql`
- `backend/app/api/v1/router.py`, `backend/app/api/v1/laboratories.py`, `backend/app/main.py`
- `backend/alembic/versions/` (`0001_initial` through `0011_sync_model_columns`)
- `backend/tests/test_branch_002_sandbox.py`, `test_branch_002_verify_workflows.py`, `test_branch_002_verify_rls_concurrency.py`, `test_auth004.py`
- `documentation/AAROGEN_BRANCH_002_VERIFY_SECURITY_REPORT.md`
- `frontend-vite/src/lib/api/endpoints.ts`, `types.ts`, `src/pages/lab/`

## Existing Implementation Found vs Gaps Closed

1. **Existing `BRANCH-002` / `AUTH-004` Sandbox:** Already provided 21 endpoints under `/sandbox/laboratories/{lab_id}/...`, `SandboxBase` (`16` tables in `branch_sandbox`), `ENABLE` + `FORCE ROW LEVEL SECURITY` on all 16 tables, `branch_sandbox.allowed()`, `branch_sandbox.publish_counts()`, and `authenticated_actor` (real JWT/session/CSRF + `FOR SHARE` row locks + `SandboxStepUp` 5-minute freshness).
2. **Gaps Closed in `BRANCH-003`:**
   - Missing branch directory/lifecycle endpoints (`GET /branches`, `GET /branches/assigned`, `PATCH /branches/{branch_id}`, `POST /branches/{branch_id}/verify-site`, `POST /branches/{branch_id}/deactivate`, `GET /branches/{branch_id}/audit-history`).
   - Missing `POST .../pathologist-assignments/{assignment_id}/revoke`, `GET .../branches/{branch_id}/handoffs`, and `POST .../legacy-attributions/{record_origin_id}/resolve`.
   - Missing `BRANCH_PROFILE` capability in `branch_sandbox.allowed()`.
   - Missing Alembic migration (`0020_branch_sandbox_schema.py` chained onto `0011_sync_model_columns`).
   - Missing typed `branchSandbox` client & `<BranchDirectoryCard />` UI integration in `frontend-vite/`.

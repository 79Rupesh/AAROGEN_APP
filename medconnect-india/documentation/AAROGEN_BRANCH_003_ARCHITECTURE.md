# AAROGEN BRANCH-003 — Architecture

## Isolation Boundary (D8)

- Production `backend/app/api/v1/router.py` and `backend/app/main.py` remain **unchanged**; `/sandbox/laboratories/...` routes are **not** mounted in production.
- All branch governance tables reside in the isolated `branch_sandbox` PostgreSQL schema (`SandboxBase`), separate from production `public` clinical tables.
- FastAPI remains the sole production clinical writer.

## Authorization Flow

1. `authenticated_actor` (`backend/app/branch_sandbox/integration.py`) extracts the real authenticated `User` (`get_current_user`) and `request.state.session_id`.
2. Any `x-sandbox-*` header is immediately rejected (`403`).
3. Mutations require fresh `SandboxStepUp` within `300` seconds (`require_fresh_step_up`) and `FOR SHARE` locks on `user_sessions`, `users`, `laboratories`, and `laboratory_memberships`.
4. Database-level authorization checks execute `branch_sandbox.allowed(site, op, resource)` and `SET LOCAL app.current_tenant_id = :lab_id` before any query or mutation.
5. Denied `401`/`403`/`404`/`409` requests record durable entries in `branch_sandbox.branch_denial_logs` via a separate denial session.

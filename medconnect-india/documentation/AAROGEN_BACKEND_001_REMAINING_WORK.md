# AAROGEN BACKEND-001 — Remaining Work & Risks

## Remaining Risks & Operational Prerequisites

1. **Filename vs Revision ID Naming Convention:** `0011_sync_model_columns.py` keeps `revision = "0011_sync_model_columns"` (numeric prefix `0011` even though it now runs after `0019_numeric_health_ids`). Renaming an existing revision ID is unnecessary and avoided to preserve compatibility, so future migrations must set `down_revision = "0011_sync_model_columns"`.
2. **Database Role Prerequisite:** Fresh PostgreSQL environments must have `medconnect_app_user` created before running `alembic upgrade head` (as `0002_auth_rls` issues `GRANT` statements to it).
3. **Production Deployment Plan Required:** Any future production rollout still requires an approved maintenance window, verified production `pg_dump` backup/restore rehearsal, and separate cutover approval.
4. **Sandbox-Only Features:** `BRANCH-002`, `PHR-001`, and `VAULT-002` remain sandboxed and are not enabled in production.

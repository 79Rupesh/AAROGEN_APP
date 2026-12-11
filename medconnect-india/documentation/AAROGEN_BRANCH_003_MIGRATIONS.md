# AAROGEN BRANCH-003 — Alembic Migrations

- **New Migration:** `backend/alembic/versions/0020_branch_sandbox_schema.py`
  - `revision = "0020_branch_sandbox_schema"`
  - `down_revision = "0011_sync_model_columns"` (the verified `BACKEND-001` head)
- **Contents:**
  - `upgrade()`: Creates `branch_sandbox` schema, creates all `16` `SandboxBase` tables (`checkfirst=True`), enables and forces RLS on all `16` tables, creates `sb_tenant_isolation` policies, grants least-privilege permissions to `medconnect_app_user`, and creates `branch_sandbox.allowed` (with `BRANCH_PROFILE`) and `branch_sandbox.publish_counts`.
  - `downgrade()`: `DROP SCHEMA IF EXISTS branch_sandbox CASCADE`.
- **Verification on Disposable PostgreSQL 18.4:**
  - Empty DB `alembic upgrade head` → `0020_branch_sandbox_schema (head)` — PASS.
  - `alembic downgrade 0011_sync_model_columns` → `alembic upgrade head` — PASS.
  - `run_parity.py --branch-review` (`alembic upgrade head`) — PASS (`6/6` pytest).
- **Production:** Not applied to production.

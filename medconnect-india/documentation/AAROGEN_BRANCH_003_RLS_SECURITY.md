# AAROGEN BRANCH-003 — PostgreSQL RLS & Security Evidence

- **Schema:** `branch_sandbox` (`16` tables).
- **RLS Flags:** `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` applied to all `16` tables in both `models.py` (`ensure_sandbox_schema`) and `0020_branch_sandbox_schema.py`.
- **Tenant & Actor Predicates:** `sb_tenant_isolation` enforces `laboratory_id = nullif(current_setting('app.current_tenant_id',true),'')::uuid`, plus `actor_id` isolation on `idempotency_records` and `session_id` isolation on `session_confirmations`.
- **Restricted Role Verification:** Tested under `medconnect_app_user` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT`) on PostgreSQL 18.4: missing context, wrong tenant, cross-lab queries, and forged `x-sandbox-*` headers fail closed (`0` rows / `403`).
- **Step-Up & Audit:** `5`-minute `SandboxStepUp` (`300s`), `X-CSRF-Token`, and atomic `SandboxAuditEvent` persistence verified.

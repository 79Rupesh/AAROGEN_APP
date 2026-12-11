# AAROGEN BRANCH-002-VERIFY — Database & RLS Review

- **PostgreSQL Version:** 18.4 (`127.0.0.1:5433/medconnect_db`, `infrastructure/test_pgdata`)
- **Isolated Schema:** `branch_sandbox` (`SandboxBase`, completely separate from production `Base.metadata`)
- **Runtime Application Role Verified:** `medconnect_app_user` (`rolsuper = False`, `rolbypassrls = False`)

## Verified RLS Tables (`ENABLE` + `FORCE ROW LEVEL SECURITY`)
All `10` tables in `RLS_TABLES` (`models.py`) were verified in `pg_class`:
- `branch_sandbox.laboratory_branches` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.branch_memberships` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.branch_admin_mandates` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.pathologist_assignments` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.pathologist_signing_keys` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.signed_reports` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.branch_record_origins` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.branch_work_handoffs` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.branch_invoices` (`relrowsecurity=True, relforcerowsecurity=True`)
- `branch_sandbox.record_ownership_reviews` (`relrowsecurity=True, relforcerowsecurity=True`)

## Database Isolation Checks
1. **Pooled Connection Cleanup (`pool_size=1, max_overflow=0`):** Transaction 1 set `app.current_tenant_id` to Lab A and read 1 row; Transaction 2 on the same physical connection without setting context returned `0` rows.
2. **Composite Foreign Key Integrity:** Inserting a `SandboxInvoice` with Lab A's `laboratory_id` and Lab B's `branch_id` raised `sqlalchemy.exc.IntegrityError` at the PostgreSQL boundary (`fk_sb_inv_branch`).
3. **Unresolved Schema Note:** `owner_tenures`, `ownership_transfers`, `idempotency_records`, `branch_audit_events`, and `branch_denial_logs` in `branch_sandbox` do not yet have RLS policies enabled.

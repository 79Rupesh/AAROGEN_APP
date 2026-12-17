# AAROGEN SECURITY-001 — Database Security

- **Least-Privilege Roles:** Application traffic connects as `medconnect_app_user` (`NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOBYPASSRLS`), separate from `medconnect_migrator`.
- **Row-Level Security:** `ENABLE` and `FORCE ROW LEVEL SECURITY` verified across `16` `public` clinical/billing tables, `16` `branch_sandbox` tables, `phr_sandbox` tables, and `booking_sandbox` tables (`0021`–`0023`).
- **Pool Isolation:** Transaction-local `set_config('app.current_tenant_id', ..., true)` ensures pooled connections start with an empty context on commit/rollback.
- **Version Alignment Note:** Acceptance tests run on PostgreSQL `18.4`, whereas `infrastructure/docker/docker-compose.yml` pins `postgres:16-alpine`; production deployment must align on the target PostgreSQL major version before cutover.

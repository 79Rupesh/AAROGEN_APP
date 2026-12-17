# AAROGEN BACKEND DATABASE CONSISTENCY

## 1. Role Separation (`infrastructure/docker/postgres/init-db.sh`)

- `medconnect_migrator`: Schema owner & Alembic migration role (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`).
- `medconnect_app_user`: Runtime FastAPI application role (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`). Subject to `FORCE ROW LEVEL SECURITY`.
- `aarogen_auth_reader`: NestJS read-only compatibility role.

## 2. Transaction-Scoped RLS & Pool Safety

- `backend/app/core/database.py` binds tenant context with `SELECT set_config('app.current_tenant_id', :tenant_id, true)` (`is_local=true`).
- PostgreSQL automatically clears `app.current_tenant_id` on transaction commit or rollback, preventing cross-tenant leakage when SQLAlchemy reuses pooled connections.
- `FORCE ROW LEVEL SECURITY` verified active on `lab_patient_records`, `test_orders`, `test_results`, `diagnostic_reports`, and `invoices`.

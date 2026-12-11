# AAROGEN BACKEND-001 — Database & Parity Test Report

All tests ran against disposable PostgreSQL 18.4 instances (`PG_BINDIR = D:\Program Files\PostgreSQL\18\bin`). No production database was touched.

## 1. Alembic CLI Verification

- Command: `alembic heads; alembic branches; alembic history`
- Exit code: `0`
- Result: Single head `0011_sync_model_columns (head)`, 0 branches, 20-revision linear chain verified.

## 2. `run_parity.py --branch-review`

- Command: `python -u test/run_parity.py --branch-review` (in `backend-nest/`)
- Exit code: `0`
- Result:
  - `alembic upgrade head` succeeded from `<base>` through `0019_numeric_health_ids` → `0011_sync_model_columns`.
  - `Branch design rehearsal passed for two labs, three branches, same-lab links and rollback.`
  - Pytest: `6 passed, 5 warnings in 11.77s`
  - Public tables: `34`, Forced RLS tables: `16`, Policies: `17`, Tenant-linked audit events: `30`.

## 3. `run_parity.py --vault002`

- Command: `python -u test/run_parity.py --vault002` (in `backend-nest/`)
- Exit code: `0`
- Result:
  - `Verified ancestry: 19 revisions. Outside lineage: ['0011_sync_model_columns']`
  - Pytest: `98 passed, 4 warnings in 61.50s`
  - `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 4. Disposable PostgreSQL 18.4 Lifecycle & RLS Verification

Executed disposable cluster checks across `db_empty`, `db_upgrade`, and `db_restore`:

1. **Empty DB upgrade to head:** `0011_sync_model_columns (head)` — PASS.
2. **Idempotent re-run of `alembic upgrade head`:** PASS.
3. **Upgrade `0019_numeric_health_ids` → `head` with existing data:** Preserved `global_patients` Verhoeff 14-digit `permanent_patient_id`, `legacy_patient_id` (`MC-P-TEST01`), and `patient_public_key`; added `ip_rate_limits.created_at` — PASS.
4. **Downgrade `0011_sync_model_columns` → `0019_numeric_health_ids` → `head`:** Preserved patient and Health ID data — PASS.
5. **Backup & restore (`pg_dump` → `psql` into `db_restore`):** Preserved `global_patients` Health ID, legacy ID, and public key — PASS.
6. **Restricted non-superuser role (`medconnect_app_user`, `NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT`) RLS check on `test_catalog`:**
   - Missing `app.current_tenant_id`: `0` rows returned — PASS.
   - Wrong `app.current_tenant_id`: `0` rows returned — PASS.
   - Matching `app.current_tenant_id`: `1` row returned — PASS.

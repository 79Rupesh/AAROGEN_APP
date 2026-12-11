# AAROGEN BACKEND-001 — Security & Production Isolation Evidence

## Production Isolation

- **Production database:** Untouched. Zero migrations, zero schema modifications, and zero data changes applied to any production database.
- **Sandbox routers:** `branch_sandbox`, `phr_sandbox`, and `vault_sandbox` remain unmounted from production FastAPI routers.
- **Production clinical writer:** Unchanged (FastAPI remains the clinical writer).
- **RLS enforcement:** Verified with restricted non-superuser PostgreSQL role `medconnect_app_user` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT`):
  - `16` public tables have `FORCE ROW LEVEL SECURITY` enabled (`clinical_entries`, `diagnostic_reports`, `lab_expenses`, `lab_invoice_voids`, `lab_invoices`, `lab_patient_records`, `lab_payments`, `laboratory_resources`, `qc_lots`, `qc_runs`, `reagent_items`, `reagent_lots`, `samples`, `test_catalog`, `test_orders`, `test_results`).
  - Missing or mismatched `app.current_tenant_id` fails closed (`0` rows).

## Data & Identity Preservation

- `global_patients.permanent_patient_id` (14-digit Verhoeff-validated Health ID via `aarogen_valid_health_id(...)`), `legacy_patient_id`, and `patient_public_key` remain intact across `0019_numeric_health_ids` → `0011_sync_model_columns` upgrades, downgrades, and `pg_dump`/`psql` restores.
